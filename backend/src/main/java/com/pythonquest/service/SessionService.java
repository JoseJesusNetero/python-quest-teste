package com.pythonquest.service;

import com.pythonquest.exception.ApiException;
import com.pythonquest.model.AuthSession;
import com.pythonquest.model.UserAccount;
import com.pythonquest.repository.AuthSessionRepository;
import com.pythonquest.repository.UserRepository;
import java.time.Duration;
import java.time.Instant;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class SessionService {

    private static final Duration TTL = Duration.ofDays(30);
    private static final String PREFIX = "Bearer ";

    private final AuthSessionRepository sessions;
    private final UserRepository users;

    public SessionService(AuthSessionRepository sessions, UserRepository users) {
        this.sessions = sessions;
        this.users = users;
    }

    @Transactional
    public String create(Long userId) {
        String token = Tokens.random(32);
        sessions.save(new AuthSession(token, userId, Instant.now().plus(TTL)));
        return token;
    }

    /** Devolve a conta dona do token "Authorization: Bearer ..." ou responde 401. */
    @Transactional(readOnly = true)
    public UserAccount requireUser(String authorization) {
        String token = extract(authorization);
        AuthSession session = token == null ? null : sessions.findById(token).orElse(null);
        if (session == null || session.getExpiresAt().isBefore(Instant.now())) {
            throw new ApiException(HttpStatus.UNAUTHORIZED, "unauthorized", "Sessão expirada. Entre novamente.");
        }
        return users.findById(session.getUserId()).orElseThrow(() ->
                new ApiException(HttpStatus.UNAUTHORIZED, "unauthorized", "Sessão expirada. Entre novamente."));
    }

    @Transactional
    public void revoke(String authorization) {
        String token = extract(authorization);
        if (token != null) {
            sessions.deleteById(token);
        }
    }

    @Transactional
    public void purgeExpired() {
        sessions.deleteByExpiresAtBefore(Instant.now());
    }

    private static String extract(String header) {
        if (header == null || !header.startsWith(PREFIX)) {
            return null;
        }
        String token = header.substring(PREFIX.length()).trim();
        return token.isEmpty() ? null : token;
    }
}
