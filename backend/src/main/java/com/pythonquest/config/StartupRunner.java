package com.pythonquest.config;

import com.pythonquest.service.AuthService;
import com.pythonquest.service.SessionService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.stereotype.Component;

/** Limpeza ao iniciar e aviso de onde o banco foi criado. */
@Component
public class StartupRunner implements ApplicationRunner {

    private static final Logger log = LoggerFactory.getLogger(StartupRunner.class);

    private final SessionService sessions;
    private final AuthService auth;
    private final String dbUrl;
    private final int port;

    public StartupRunner(SessionService sessions, AuthService auth,
                         @Value("${spring.datasource.url}") String dbUrl,
                         @Value("${server.port}") int port) {
        this.sessions = sessions;
        this.auth = auth;
        this.dbUrl = dbUrl;
        this.port = port;
    }

    @Override
    public void run(ApplicationArguments args) {
        try {
            sessions.purgeExpired();
            auth.purgeExpiredTokens();
        } catch (RuntimeException e) {
            log.warn("Limpeza inicial ignorada: {}", e.getMessage());
        }
        log.info("Python Quest API pronta em http://localhost:{}  (banco: {})", port, dbUrl);
    }
}
