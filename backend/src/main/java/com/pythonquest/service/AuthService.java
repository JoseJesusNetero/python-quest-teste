package com.pythonquest.service;

import com.pythonquest.dto.AuthResponse;
import com.pythonquest.dto.LoginRequest;
import com.pythonquest.dto.RegisterRequest;
import com.pythonquest.dto.RegisterResponse;
import com.pythonquest.dto.ResendRequest;
import com.pythonquest.exception.ApiException;
import com.pythonquest.mapper.UserMapper;
import com.pythonquest.model.EmailToken;
import com.pythonquest.model.UserAccount;
import com.pythonquest.repository.EmailTokenRepository;
import com.pythonquest.repository.UserRepository;
import java.time.Duration;
import java.time.Instant;
import java.util.Locale;
import java.util.regex.Pattern;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class AuthService {

    private static final Logger log = LoggerFactory.getLogger(AuthService.class);
    private static final Pattern EMAIL = Pattern.compile("^[^\\s@]+@[^\\s@]+\\.[^\\s@]{2,}$");
    private static final Duration CONFIRM_TTL = Duration.ofHours(24);
    private static final int MIN_PASSWORD = 6;
    private static final int MAX_PASSWORD = 72; // limite do BCrypt

    private final UserRepository users;
    private final EmailTokenRepository emailTokens;
    private final SessionService sessions;
    private final EmailService mail;
    private final PasswordEncoder encoder;
    private final UserMapper mapper;
    private final boolean autoConfirm;

    public AuthService(UserRepository users, EmailTokenRepository emailTokens, SessionService sessions,
                       EmailService mail, PasswordEncoder encoder, UserMapper mapper,
                       @Value("${pythonquest.auto-confirm:false}") boolean autoConfirm) {
        this.users = users;
        this.emailTokens = emailTokens;
        this.sessions = sessions;
        this.mail = mail;
        this.encoder = encoder;
        this.mapper = mapper;
        this.autoConfirm = autoConfirm;
    }

    // ---------------------------------------------------------------- cadastro

    @Transactional
    public RegisterResponse register(RegisterRequest req, String publicBase) {
        String username = clean(req.username());
        String email = clean(req.email()).toLowerCase(Locale.ROOT);
        String password = req.password() == null ? "" : req.password();
        String confirm = req.confirmPassword() == null ? "" : req.confirmPassword();

        if (username.length() < 3 || username.length() > 30) {
            throw bad("invalid_username", "Escolha um nome de usuário com 3 a 30 caracteres.", "username");
        }
        if (!EMAIL.matcher(email).matches()) {
            throw bad("invalid_email", "E-mail inválido. Exemplo: voce@email.com", "email");
        }
        if (password.length() < MIN_PASSWORD) {
            throw bad("weak_password", "A senha precisa ter no mínimo 6 caracteres.", "password");
        }
        if (password.length() > MAX_PASSWORD) {
            throw bad("weak_password", "A senha pode ter no máximo 72 caracteres.", "password");
        }
        if (!password.equals(confirm)) {
            throw bad("password_mismatch", "As senhas não coincidem.", "confirm");
        }

        // Verificação prévia de duplicidade (antes de gravar qualquer coisa)
        if (users.existsByEmail(email)) {
            throw emailTaken();
        }
        if (users.existsByUsernameKey(username.toLowerCase(Locale.ROOT))) {
            throw usernameTaken();
        }

        UserAccount user;
        try {
            user = users.saveAndFlush(new UserAccount(email, username, encoder.encode(password)));
        } catch (DataIntegrityViolationException e) {
            // Outro pedido pegou o e-mail/usuário entre a checagem e a gravação
            if (users.existsByEmail(email)) {
                throw emailTaken();
            }
            throw usernameTaken();
        }

        if (autoConfirm && !mail.isConfigured()) {
            user.setConfirmed(true);
            users.save(user);
            String token = sessions.create(user.getId());
            return new RegisterResponse(true, email, false, false, null, null, true, token, mapper.toDto(user));
        }

        Delivery delivery = sendConfirmation(user, req.redirectTo(), publicBase);
        return new RegisterResponse(true, email, true, delivery.sent(), delivery.devUrl(), delivery.devToken(),
                null, null, null);
    }

    @Transactional
    public RegisterResponse resend(ResendRequest req, String publicBase) {
        String email = clean(req.email()).toLowerCase(Locale.ROOT);
        UserAccount user = users.findByEmail(email).orElseThrow(() ->
                new ApiException(HttpStatus.NOT_FOUND, "email_not_found", "E-mail não encontrado.", "email"));
        if (user.isConfirmed()) {
            throw new ApiException(HttpStatus.CONFLICT, "already_confirmed",
                    "Este e-mail já foi confirmado. Pode entrar normalmente.");
        }
        Delivery delivery = sendConfirmation(user, req.redirectTo(), publicBase);
        return new RegisterResponse(true, email, true, delivery.sent(), delivery.devUrl(), delivery.devToken(),
                null, null, null);
    }

    // ------------------------------------------------------------------- login

    @Transactional
    public AuthResponse login(LoginRequest req) {
        String email = clean(req.email()).toLowerCase(Locale.ROOT);
        String password = req.password() == null ? "" : req.password();

        if (!EMAIL.matcher(email).matches()) {
            throw bad("invalid_email", "E-mail inválido. Exemplo: voce@email.com", "email");
        }
        if (password.isEmpty()) {
            throw bad("missing_password", "Digite sua senha.", "password");
        }

        UserAccount user = users.findByEmail(email).orElseThrow(() ->
                new ApiException(HttpStatus.NOT_FOUND, "email_not_found", "E-mail não encontrado", "email"));

        if (!encoder.matches(password, user.getPasswordHash())) {
            throw new ApiException(HttpStatus.UNAUTHORIZED, "wrong_password",
                    "Senha incorreta — a senha deve ter no mínimo 6 caracteres", "password");
        }
        if (!user.isConfirmed()) {
            throw new ApiException(HttpStatus.FORBIDDEN, "email_not_confirmed",
                    "Seu e-mail ainda não foi confirmado. Verifique sua caixa de entrada (e o spam) e clique no link.");
        }
        return new AuthResponse(sessions.create(user.getId()), mapper.toDto(user));
    }

    // ------------------------------------------------------ confirmação de e-mail

    /** Confirma o e-mail e já inicia a sessão (login automático). */
    @Transactional
    public AuthResponse confirm(String token) {
        UserAccount user = consumeToken(token);
        return new AuthResponse(sessions.create(user.getId()), mapper.toDto(user));
    }

    /** Valida o token e marca a conta como confirmada. */
    @Transactional
    public UserAccount consumeToken(String token) {
        String value = clean(token);
        EmailToken stored = value.isEmpty() ? null : emailTokens.findById(value).orElse(null);
        if (stored == null) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "invalid_token",
                    "Link de confirmação inválido. Peça um novo e-mail.");
        }
        if (stored.getExpiresAt().isBefore(Instant.now())) {
            throw new ApiException(HttpStatus.GONE, "expired_token",
                    "Este link expirou. Peça um novo e-mail de confirmação.");
        }
        UserAccount user = users.findById(stored.getUserId()).orElseThrow(() ->
                new ApiException(HttpStatus.NOT_FOUND, "user_not_found", "Conta não encontrada."));
        if (stored.isUsed() || user.isConfirmed()) {
            throw new ApiException(HttpStatus.CONFLICT, "already_confirmed",
                    "Este e-mail já foi confirmado. Entre com seu e-mail e senha.");
        }
        stored.setUsed(true);
        emailTokens.save(stored);
        user.setConfirmed(true);
        return users.save(user);
    }

    @Transactional
    public void purgeExpiredTokens() {
        emailTokens.deleteByExpiresAtBefore(Instant.now().minus(Duration.ofDays(7)));
    }

    // ----------------------------------------------------------------- helpers

    private record Delivery(boolean sent, String devUrl, String devToken) {
    }

    /**
     * Grava o token no banco e envia o link por SMTP. Sem SMTP (ou se falhar) o e-mail é
     * simulado: o link aparece no terminal e volta na resposta para o botão "modo de teste".
     */
    private Delivery sendConfirmation(UserAccount user, String redirectTo, String publicBase) {
        String token = Tokens.random(24);
        emailTokens.save(new EmailToken(token, user.getId(), Instant.now().plus(CONFIRM_TTL)));

        String base = redirectTo != null && !redirectTo.isBlank() ? redirectTo.trim() : "/auth/callback";
        String appLink = base + (base.contains("?") ? "&" : "?") + "token=" + token;
        String browserLink = publicBase + "/confirm?token=" + token;

        String body = "Olá, " + user.getUsername() + "!\n\n"
                + "Confirme seu e-mail para começar a jogar:\n" + appLink + "\n\n"
                + "Se o link acima não abrir, use este:\n" + browserLink + "\n\n"
                + "O link vale por 24 horas.";
        if (mail.send(user.getEmail(), "Confirme seu e-mail - Python Quest", body)) {
            return new Delivery(true, null, null);
        }

        log.info("\n[e-mail simulado] Link de confirmação para {}:\n  {}\n  (ou abra no navegador: {})\n",
                user.getEmail(), appLink, browserLink);
        return new Delivery(false, appLink, token);
    }

    private static String clean(String value) {
        return value == null ? "" : value.trim();
    }

    private static ApiException bad(String code, String message, String field) {
        return new ApiException(HttpStatus.BAD_REQUEST, code, message, field);
    }

    private static ApiException emailTaken() {
        return new ApiException(HttpStatus.CONFLICT, "email_taken", "E-mail já cadastrado", "email");
    }

    private static ApiException usernameTaken() {
        return new ApiException(HttpStatus.CONFLICT, "username_taken", "Nome de usuário já em uso", "username");
    }
}
