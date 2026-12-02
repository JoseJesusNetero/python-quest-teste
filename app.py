"""Python Quest - local backend (Flask + SQLite). No cloud services.

Run with:  npm start      (starts this API and the Expo app together)
     or:   python app.py  (API only)

* Creates database.db next to this file on first start (all tables included).
* Passwords are hashed with werkzeug.security (pbkdf2) - never stored in plain text.
* Every SQL call is wrapped in try/except; the client always receives a JSON
  error with a clear message instead of a raw server crash.
* E-mail confirmation: the token is saved in SQLite. If SMTP_HOST is set the
  link is e-mailed; otherwise it is "sent" locally: printed in this terminal,
  stored in the `email_outbox` table and returned as `dev_confirm_url` so the
  app can show a test button.
"""
import os
import re
import secrets
import smtplib
import sqlite3
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from flask import Flask, g, jsonify, request
from werkzeug.exceptions import HTTPException
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "database.db"))
PORT = int(os.environ.get("API_PORT", "5055"))
XP_PER_LEVEL = 500
MAX_XP_PER_CALL = 1000
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
CONFIRM_TTL = timedelta(hours=24)
SESSION_TTL = timedelta(days=30)

app = Flask(__name__)


# ------------------------------------------------------------------ errors
class ApiFail(Exception):
    """A handled, user-facing failure (validation, wrong password, ...)."""

    def __init__(self, code, message, status=400, field=None, **extra):
        super().__init__(message)
        self.code, self.message, self.status, self.field, self.extra = code, message, status, field, extra


class DbFail(ApiFail):
    def __init__(self, exc):
        print(f"[db] erro SQLite: {exc}")
        super().__init__("database_error", "Não foi possível acessar o banco de dados. Tente novamente em instantes.", 503)


def error_response(err):
    body = {"error": err.code, "message": err.message, "field": err.field}
    body.update(err.extra)
    return jsonify(body), err.status


@app.errorhandler(ApiFail)
def handle_api_fail(err):
    return error_response(err)


@app.errorhandler(HTTPException)
def handle_http(err):
    return jsonify({"error": "http_error", "message": err.description or "Requisição inválida.", "field": None}), err.code or 400


@app.errorhandler(Exception)
def handle_unexpected(err):
    print(f"[erro inesperado] {type(err).__name__}: {err}")
    return jsonify({"error": "server", "message": "Erro inesperado no servidor. Tente novamente.", "field": None}), 500


# ---------------------------------------------------------------- database
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    confirmed     INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS profiles (
    user_id    INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    username   TEXT NOT NULL,
    xp         INTEGER NOT NULL DEFAULT 0,
    stars      INTEGER NOT NULL DEFAULT 0,
    level      INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS xp_events (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    amount     INTEGER NOT NULL,
    source     TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
    token      TEXT PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT NOT NULL,
    expires_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS email_tokens (
    token      TEXT PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TEXT NOT NULL,
    used       INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS email_outbox (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    to_email   TEXT NOT NULL,
    link       TEXT NOT NULL,
    delivered  INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions(user_id);
CREATE INDEX IF NOT EXISTS idx_xp_user ON xp_events(user_id);
"""


def now():
    return datetime.now(timezone.utc)


def iso(dt):
    return dt.isoformat()


def connect():
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


def get_db():
    if "db" not in g:
        try:
            g.db = connect()
        except sqlite3.Error as exc:
            raise DbFail(exc)
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        try:
            db.close()
        except sqlite3.Error:
            pass


def one(sql, params=()):
    try:
        return get_db().execute(sql, params).fetchone()
    except sqlite3.Error as exc:
        raise DbFail(exc)


def run(sql, params=()):
    """Executes one write statement and commits. Rolls back on failure."""
    db = get_db()
    try:
        cur = db.execute(sql, params)
        db.commit()
        return cur
    except sqlite3.Error as exc:
        db.rollback()
        raise DbFail(exc)


def transaction(fn):
    """Runs fn(db) atomically."""
    db = get_db()
    try:
        result = fn(db)
        db.commit()
        return result
    except sqlite3.Error as exc:
        db.rollback()
        raise DbFail(exc)


def migrate_legacy(con):
    """Upgrades a database.db made by an earlier version (users had username/xp columns)."""
    cols = {r["name"] for r in con.execute("PRAGMA table_info(users)").fetchall()}
    if "username" not in cols:
        return
    print("[db] migrando banco antigo...")
    con.execute("ALTER TABLE users RENAME TO users_old")
    con.executescript(SCHEMA)
    con.execute(
        "INSERT INTO users (id, email, password_hash, confirmed, created_at) "
        "SELECT id, email, password_hash, confirmed, created_at FROM users_old"
    )
    con.execute(
        "INSERT INTO profiles (user_id, username, xp, stars, level, updated_at) "
        "SELECT id, username, xp, stars, level, created_at FROM users_old"
    )
    con.execute("DROP TABLE users_old")


def init_db():
    con = connect()
    try:
        try:
            con.execute("PRAGMA journal_mode = WAL")
        except sqlite3.Error:
            pass  # some file systems (e.g. shared storage) do not support WAL
        tables = {r["name"] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "users" in tables:
            migrate_legacy(con)
        con.executescript(SCHEMA)
        con.commit()
    except sqlite3.Error as exc:
        print(f"[db] falha ao preparar o banco: {exc}")
        raise
    finally:
        con.close()


# ----------------------------------------------------------------- helpers
@app.after_request
def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return resp


@app.route("/api/<path:_p>", methods=["OPTIONS"])
def preflight(_p):
    return ("", 204)


def body():
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def text(data, key):
    value = data.get(key, "")
    return value.strip() if isinstance(value, str) else ""


def public_user(row):
    return {
        "id": row["id"],
        "username": row["username"],
        "email": row["email"],
        "xp": row["xp"],
        "stars": row["stars"],
        "level": row["level"],
        "confirmed": bool(row["confirmed"]),
    }


USER_SQL = (
    "SELECT u.id, u.email, u.confirmed, p.username, p.xp, p.stars, p.level "
    "FROM users u JOIN profiles p ON p.user_id = u.id "
)


def load_user(user_id):
    row = one(USER_SQL + "WHERE u.id = ?", (user_id,))
    if row is None:
        raise ApiFail("user_not_found", "Conta não encontrada.", 404)
    return row


def new_session(user_id):
    token = secrets.token_urlsafe(32)
    stamp = now()
    run(
        "INSERT INTO sessions (token, user_id, created_at, expires_at) VALUES (?, ?, ?, ?)",
        (token, user_id, iso(stamp), iso(stamp + SESSION_TTL)),
    )
    return token


def bearer():
    header = request.headers.get("Authorization", "")
    return header[7:] if header.startswith("Bearer ") else ""


def require_user():
    token = bearer()
    if not token:
        raise ApiFail("unauthorized", "Sessão expirada. Entre novamente.", 401)
    row = one(
        "SELECT s.user_id, s.expires_at FROM sessions s WHERE s.token = ?",
        (token,),
    )
    if row is None or row["expires_at"] < iso(now()):
        raise ApiFail("unauthorized", "Sessão expirada. Entre novamente.", 401)
    return load_user(row["user_id"])


def send_confirmation(user_id, email, username, redirect_to):
    """Saves a token in SQLite and e-mails the link (or simulates it locally)."""
    token = secrets.token_urlsafe(24)
    stamp = now()
    run(
        "INSERT INTO email_tokens (token, user_id, expires_at) VALUES (?, ?, ?)",
        (token, user_id, iso(stamp + CONFIRM_TTL)),
    )

    base = redirect_to if isinstance(redirect_to, str) and redirect_to else "/auth/callback"
    link = f"{base}{'&' if '?' in base else '?'}token={token}"
    local_link = f"{request.host_url}confirm?token={token}"

    host = os.environ.get("SMTP_HOST")
    if host:
        try:
            msg = EmailMessage()
            msg["Subject"] = "Confirme seu e-mail - Python Quest"
            msg["From"] = os.environ.get("SMTP_FROM", os.environ.get("SMTP_USER", "no-reply@pythonquest.local"))
            msg["To"] = email
            msg.set_content(
                f"Olá, {username}!\n\nConfirme seu e-mail para começar a jogar:\n{link}\n\n"
                f"Se o link acima não abrir, use este:\n{local_link}\n\nO link vale por 24 horas."
            )
            port = int(os.environ.get("SMTP_PORT", "587"))
            smtp_cls = smtplib.SMTP_SSL if port == 465 else smtplib.SMTP
            with smtp_cls(host, port, timeout=10) as smtp:
                if port != 465:
                    smtp.starttls()
                if os.environ.get("SMTP_USER"):
                    smtp.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASSWORD", ""))
                smtp.send_message(msg)
            try:
                run(
                    "INSERT INTO email_outbox (to_email, link, delivered, created_at) VALUES (?, ?, 1, ?)",
                    (email, link, iso(stamp)),
                )
            except ApiFail:
                pass
            return {"email_sent": True}
        except Exception as exc:  # never crash: fall back to local test mode
            print(f"[email] SMTP falhou ({exc}); usando modo de teste local")

    try:
        run(
            "INSERT INTO email_outbox (to_email, link, delivered, created_at) VALUES (?, ?, 0, ?)",
            (email, link, iso(stamp)),
        )
    except ApiFail:
        pass
    print(
        f"\n[e-mail simulado] Link de confirmação para {email}:\n  {link}\n"
        f"  (ou abra no navegador: {local_link})\n"
    )
    return {"email_sent": False, "dev_confirm_url": link, "dev_token": token}


# ------------------------------------------------------------------ routes
@app.get("/api/health")
def health():
    one("SELECT 1")
    return jsonify({"ok": True})


@app.post("/api/register")
def register():
    data = body()
    username = text(data, "username")
    email = text(data, "email").lower()
    password = data.get("password") if isinstance(data.get("password"), str) else ""
    confirm = data.get("confirm_password") if isinstance(data.get("confirm_password"), str) else ""

    if len(username) < 3 or len(username) > 30:
        raise ApiFail("invalid_username", "Escolha um nome de usuário com 3 a 30 caracteres.", field="username")
    if not EMAIL_RE.match(email):
        raise ApiFail("invalid_email", "E-mail inválido. Exemplo: voce@email.com", field="email")
    if len(password) < 6:
        raise ApiFail("weak_password", "A senha precisa ter pelo menos 6 caracteres.", field="password")
    if password != confirm:
        raise ApiFail("password_mismatch", "As senhas não coincidem.", field="confirm")

    if one("SELECT 1 FROM users WHERE email = ?", (email,)):
        raise ApiFail("email_taken", "E-mail já cadastrado. Toque em \"Entrar\" para acessar sua conta.", 409, "email")

    pw_hash = generate_password_hash(password)
    stamp = iso(now())

    def create(db):
        cur = db.execute(
            "INSERT INTO users (email, password_hash, created_at) VALUES (?, ?, ?)",
            (email, pw_hash, stamp),
        )
        db.execute(
            "INSERT INTO profiles (user_id, username, updated_at) VALUES (?, ?, ?)",
            (cur.lastrowid, username, stamp),
        )
        return cur.lastrowid

    try:
        user_id = transaction(create)
    except DbFail:
        # A concurrent request may have taken the e-mail between the check and the insert
        if one("SELECT 1 FROM users WHERE email = ?", (email,)):
            raise ApiFail("email_taken", "E-mail já cadastrado. Toque em \"Entrar\" para acessar sua conta.", 409, "email")
        raise

    info = send_confirmation(user_id, email, username, data.get("redirect_to"))
    return jsonify({"ok": True, "email": email, "confirmation_required": True, **info}), 201


@app.post("/api/login")
def login():
    data = body()
    email = text(data, "email").lower()
    password = data.get("password") if isinstance(data.get("password"), str) else ""

    if not EMAIL_RE.match(email):
        raise ApiFail("invalid_email", "E-mail inválido. Exemplo: voce@email.com", field="email")
    if not password:
        raise ApiFail("missing_password", "Digite sua senha.", field="password")

    user = one("SELECT id, password_hash, confirmed FROM users WHERE email = ?", (email,))
    if user is None:
        raise ApiFail("email_not_found", "E-mail não cadastrado. Confira o e-mail ou crie uma conta.", 404, "email")
    if not check_password_hash(user["password_hash"], password):
        raise ApiFail("wrong_password", "Senha incorreta, tente novamente.", 401, "password")
    if not user["confirmed"]:
        raise ApiFail(
            "email_not_confirmed",
            "Seu e-mail ainda não foi confirmado. Verifique sua caixa de entrada (e o spam) e clique no link.",
            403,
        )
    token = new_session(user["id"])
    return jsonify({"token": token, "user": public_user(load_user(user["id"]))})


@app.post("/api/resend")
def resend():
    data = body()
    email = text(data, "email").lower()
    row = one(USER_SQL + "WHERE u.email = ?", (email,))
    if row is None:
        raise ApiFail("email_not_found", "E-mail não cadastrado.", 404, "email")
    if row["confirmed"]:
        raise ApiFail("already_confirmed", "Este e-mail já foi confirmado. Pode entrar normalmente.", 409)
    info = send_confirmation(row["id"], row["email"], row["username"], data.get("redirect_to"))
    return jsonify({"ok": True, **info})


def consume_token(token):
    """Validates a confirmation token and marks the user as confirmed. Returns the user id."""
    row = one("SELECT user_id, expires_at FROM email_tokens WHERE token = ?", (token,)) if token else None
    if row is None:
        raise ApiFail("invalid_token", "Link de confirmação inválido. Peça um novo e-mail.", 400)
    if row["expires_at"] < iso(now()):
        raise ApiFail("expired_token", "Este link expirou. Peça um novo e-mail de confirmação.", 410)

    def mark(db):
        db.execute("UPDATE users SET confirmed = 1 WHERE id = ?", (row["user_id"],))
        db.execute("UPDATE email_tokens SET used = 1 WHERE token = ?", (token,))

    transaction(mark)
    return row["user_id"]


@app.post("/api/confirm")
def confirm():
    """Confirms the e-mail and starts a session (automatic login)."""
    user_id = consume_token(text(body(), "token"))
    return jsonify({"token": new_session(user_id), "user": public_user(load_user(user_id))})


@app.get("/confirm")
def confirm_page():
    """Plain page for the link printed in the terminal (works without the app open)."""
    try:
        consume_token(request.args.get("token", ""))
        title, msg = "E-mail confirmado!", "Volte ao Python Quest e toque em “Já confirmei, entrar”."
    except ApiFail as err:
        title, msg = "Não foi possível confirmar", err.message
    html = (
        "<!doctype html><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<body style='margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;"
        "background:#102D52;color:#fff;font-family:sans-serif;text-align:center;padding:24px'>"
        f"<div><h1 style='color:#FFD34E'>{title}</h1><p>{msg}</p></div></body>"
    )
    return html, 200, {"Content-Type": "text/html; charset=utf-8"}


@app.get("/api/dev/outbox")
def dev_outbox():
    """Test helper: latest simulated e-mails. Disabled when SMTP is configured."""
    if os.environ.get("SMTP_HOST"):
        raise ApiFail("disabled", "Indisponível quando o SMTP está configurado.", 404)
    email = request.args.get("email", "").strip().lower()
    try:
        rows = get_db().execute(
            "SELECT to_email, link, created_at FROM email_outbox "
            + ("WHERE to_email = ? " if email else "")
            + "ORDER BY id DESC LIMIT 10",
            (email,) if email else (),
        ).fetchall()
    except sqlite3.Error as exc:
        raise DbFail(exc)
    return jsonify({"emails": [dict(r) for r in rows]})


@app.get("/api/me")
def me():
    return jsonify({"user": public_user(require_user())})


@app.post("/api/logout")
def logout():
    token = bearer()
    if token:
        run("DELETE FROM sessions WHERE token = ?", (token,))
    return jsonify({"ok": True})


@app.post("/api/xp")
def add_xp():
    user = require_user()
    data = body()
    amount = data.get("amount", 0)
    if isinstance(amount, bool) or not isinstance(amount, (int, float, str)):
        amount = 0
    try:
        amount = int(amount)
    except (TypeError, ValueError):
        amount = 0
    if amount <= 0 or amount > MAX_XP_PER_CALL:
        raise ApiFail("invalid_amount", "Quantidade de XP inválida.", 400)
    source = text(data, "source")[:60] or None

    xp = user["xp"] + amount
    stamp = iso(now())

    def award(db):
        db.execute(
            "UPDATE profiles SET xp = ?, stars = stars + 1, level = ?, updated_at = ? WHERE user_id = ?",
            (xp, xp // XP_PER_LEVEL + 1, stamp, user["id"]),
        )
        db.execute(
            "INSERT INTO xp_events (user_id, amount, source, created_at) VALUES (?, ?, ?, ?)",
            (user["id"], amount, source, stamp),
        )

    transaction(award)
    return jsonify({"user": public_user(load_user(user["id"]))})


def purge_expired():
    """Housekeeping at startup; failures are harmless."""
    try:
        con = connect()
        con.execute("DELETE FROM sessions WHERE expires_at < ?", (iso(now()),))
        con.execute("DELETE FROM email_tokens WHERE expires_at < ? OR used = 1", (iso(now() - timedelta(days=7)),))
        con.commit()
        con.close()
    except sqlite3.Error as exc:
        print(f"[db] limpeza ignorada: {exc}")


init_db()
purge_expired()

if __name__ == "__main__":
    print(f"Python Quest API em http://localhost:{PORT}  (banco: {DB_PATH})")
    app.run(host="0.0.0.0", port=PORT, debug=False, threaded=True)
