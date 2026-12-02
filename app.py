"""Python Quest - local authentication backend (Flask + SQLite).

Run with:  python app.py        (or `npm start`, which starts this and the app)

* Creates database.db next to this file the first time it runs.
* Passwords are hashed with werkzeug.security (never stored in plain text).
* E-mail confirmation: if SMTP_HOST is set the link is e-mailed; otherwise the
  link is printed in this terminal and returned as `dev_confirm_url` so it can
  be tested locally with no external service.
"""
import os
import re
import secrets
import smtplib
import sqlite3
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from flask import Flask, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "database.db"))
PORT = int(os.environ.get("API_PORT", "5055"))
XP_PER_LEVEL = 500
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
CONFIRM_TTL = timedelta(hours=24)
SESSION_TTL = timedelta(days=30)

app = Flask(__name__)


# ----------------------------------------------------------------- database
SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    confirmed     INTEGER NOT NULL DEFAULT 0,
    xp            INTEGER NOT NULL DEFAULT 0,
    stars         INTEGER NOT NULL DEFAULT 0,
    level         INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS email_tokens (
    token      TEXT PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TEXT NOT NULL,
    used       INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS sessions (
    token      TEXT PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TEXT NOT NULL
);
"""


def now():
    return datetime.now(timezone.utc)


def iso(dt):
    return dt.isoformat()


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    con = sqlite3.connect(DB_PATH)
    con.executescript(SCHEMA)
    con.commit()
    con.close()


# ------------------------------------------------------------------ helpers
@app.after_request
def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return resp


@app.route("/api/<path:_p>", methods=["OPTIONS"])
def preflight(_p):
    return ("", 204)


def fail(code, message, status=400, field=None, **extra):
    body = {"error": code, "message": message, "field": field}
    body.update(extra)
    return jsonify(body), status


def body():
    return request.get_json(silent=True) or {}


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


def new_session(db, user_id):
    token = secrets.token_urlsafe(32)
    db.execute(
        "INSERT INTO sessions (token, user_id, expires_at) VALUES (?, ?, ?)",
        (token, user_id, iso(now() + SESSION_TTL)),
    )
    db.commit()
    return token


def current_user():
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    db = get_db()
    row = db.execute(
        "SELECT u.*, s.expires_at AS s_exp FROM sessions s JOIN users u ON u.id = s.user_id WHERE s.token = ?",
        (header[7:],),
    ).fetchone()
    if row is None or row["s_exp"] < iso(now()):
        return None
    return row


def send_confirmation(db, user, redirect_to):
    """Stores a token and e-mails the link (or exposes it for local testing)."""
    token = secrets.token_urlsafe(24)
    db.execute(
        "INSERT INTO email_tokens (token, user_id, expires_at) VALUES (?, ?, ?)",
        (token, user["id"], iso(now() + CONFIRM_TTL)),
    )
    db.commit()

    base = redirect_to or "/auth/callback"
    link = f"{base}{'&' if '?' in base else '?'}token={token}"

    host = os.environ.get("SMTP_HOST")
    if host:
        try:
            msg = EmailMessage()
            msg["Subject"] = "Confirme seu e-mail - Python Quest"
            msg["From"] = os.environ.get("SMTP_FROM", os.environ.get("SMTP_USER", "no-reply@pythonquest.local"))
            msg["To"] = user["email"]
            msg.set_content(
                f"Olá, {user['username']}!\n\nConfirme seu e-mail para começar a jogar:\n{link}\n\n"
                "O link vale por 24 horas."
            )
            with smtplib.SMTP(host, int(os.environ.get("SMTP_PORT", "587")), timeout=10) as smtp:
                smtp.starttls()
                if os.environ.get("SMTP_USER"):
                    smtp.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASSWORD", ""))
                smtp.send_message(msg)
            return {"email_sent": True}
        except Exception as exc:  # fall back to local test mode
            print(f"[email] SMTP failed ({exc}); using local test mode")

    print(f"\n[e-mail simulado] Link de confirmação para {user['email']}:\n  {link}\n")
    return {"email_sent": False, "dev_confirm_url": link, "dev_token": token}


# ------------------------------------------------------------------- routes
@app.get("/api/health")
def health():
    return jsonify({"ok": True})


@app.post("/api/register")
def register():
    data = body()
    username = str(data.get("username", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    confirm = str(data.get("confirm_password", ""))

    if len(username) < 3:
        return fail("invalid_username", "Escolha um nome de usuário com pelo menos 3 caracteres.", field="username")
    if not EMAIL_RE.match(email):
        return fail("invalid_email", "E-mail inválido. Exemplo: voce@email.com", field="email")
    if len(password) < 6:
        return fail("weak_password", "A senha precisa ter pelo menos 6 caracteres.", field="password")
    if password != confirm:
        return fail("password_mismatch", "As senhas não coincidem.", field="confirm")

    db = get_db()
    if db.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone():
        return fail("email_taken", "E-mail já cadastrado. Toque em \"Entrar\" para acessar sua conta.", 409, "email")

    cur = db.execute(
        "INSERT INTO users (username, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
        (username, email, generate_password_hash(password), iso(now())),
    )
    db.commit()
    user = db.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
    info = send_confirmation(db, user, data.get("redirect_to"))
    return jsonify({"ok": True, "email": email, "confirmation_required": True, **info}), 201


@app.post("/api/login")
def login():
    data = body()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not EMAIL_RE.match(email):
        return fail("invalid_email", "E-mail inválido. Exemplo: voce@email.com", field="email")
    if not password:
        return fail("missing_password", "Digite sua senha.", field="password")

    db = get_db()
    user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if user is None:
        return fail("email_not_found", "Email não cadastrado. Confira o e-mail ou crie uma conta.", 404, "email")
    if not check_password_hash(user["password_hash"], password):
        return fail("wrong_password", "Senha incorreta, tente novamente.", 401, "password")
    if not user["confirmed"]:
        return fail(
            "email_not_confirmed",
            "Seu e-mail ainda não foi confirmado. Verifique sua caixa de entrada (e o spam) e clique no link.",
            403,
        )
    return jsonify({"token": new_session(db, user["id"]), "user": public_user(user)})


@app.post("/api/resend")
def resend():
    data = body()
    email = str(data.get("email", "")).strip().lower()
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
    if user is None:
        return fail("email_not_found", "Email não cadastrado.", 404, "email")
    if user["confirmed"]:
        return fail("already_confirmed", "Este e-mail já foi confirmado. Pode entrar normalmente.", 409)
    info = send_confirmation(db, user, data.get("redirect_to"))
    return jsonify({"ok": True, **info})


@app.post("/api/confirm")
def confirm():
    """Marks the e-mail as confirmed and starts a session (automatic login)."""
    token = str(body().get("token", ""))
    db = get_db()
    row = db.execute("SELECT * FROM email_tokens WHERE token = ?", (token,)).fetchone()
    if row is None:
        return fail("invalid_token", "Link de confirmação inválido. Peça um novo e-mail.", 400)
    if row["expires_at"] < iso(now()):
        return fail("expired_token", "Este link expirou. Peça um novo e-mail de confirmação.", 410)
    db.execute("UPDATE users SET confirmed = 1 WHERE id = ?", (row["user_id"],))
    db.execute("UPDATE email_tokens SET used = 1 WHERE token = ?", (token,))
    db.commit()
    user = db.execute("SELECT * FROM users WHERE id = ?", (row["user_id"],)).fetchone()
    return jsonify({"token": new_session(db, user["id"]), "user": public_user(user)})


@app.get("/api/me")
def me():
    user = current_user()
    if user is None:
        return fail("unauthorized", "Sessão expirada. Entre novamente.", 401)
    return jsonify({"user": public_user(user)})


@app.post("/api/logout")
def logout():
    header = request.headers.get("Authorization", "")
    if header.startswith("Bearer "):
        db = get_db()
        db.execute("DELETE FROM sessions WHERE token = ?", (header[7:],))
        db.commit()
    return jsonify({"ok": True})


@app.post("/api/xp")
def add_xp():
    user = current_user()
    if user is None:
        return fail("unauthorized", "Sessão expirada. Entre novamente.", 401)
    try:
        amount = int(body().get("amount", 0))
    except (TypeError, ValueError):
        amount = 0
    if amount <= 0 or amount > 1000:
        return fail("invalid_amount", "Quantidade de XP inválida.", 400)
    xp = user["xp"] + amount
    db = get_db()
    db.execute(
        "UPDATE users SET xp = ?, stars = stars + 1, level = ? WHERE id = ?",
        (xp, xp // XP_PER_LEVEL + 1, user["id"]),
    )
    db.commit()
    updated = db.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
    return jsonify({"user": public_user(updated)})


init_db()

if __name__ == "__main__":
    print(f"Python Quest API em http://localhost:{PORT}  (banco: {DB_PATH})")
    app.run(host="0.0.0.0", port=PORT, debug=False)
