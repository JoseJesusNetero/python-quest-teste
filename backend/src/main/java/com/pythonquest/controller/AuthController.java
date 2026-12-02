package com.pythonquest.controller;

import com.pythonquest.dto.AuthResponse;
import com.pythonquest.dto.ConfirmRequest;
import com.pythonquest.dto.LoginRequest;
import com.pythonquest.dto.RegisterRequest;
import com.pythonquest.dto.RegisterResponse;
import com.pythonquest.dto.ResendRequest;
import com.pythonquest.service.AuthService;
import com.pythonquest.service.SessionService;
import jakarta.servlet.http.HttpServletRequest;
import java.util.Map;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.servlet.support.ServletUriComponentsBuilder;

@RestController
@RequestMapping("/api")
public class AuthController {

    private final AuthService auth;
    private final SessionService sessions;

    public AuthController(AuthService auth, SessionService sessions) {
        this.auth = auth;
        this.sessions = sessions;
    }

    @GetMapping("/health")
    public Map<String, Object> health() {
        return Map.of("ok", true);
    }

    @PostMapping("/register")
    public ResponseEntity<RegisterResponse> register(@RequestBody RegisterRequest body, HttpServletRequest request) {
        return ResponseEntity.status(HttpStatus.CREATED).body(auth.register(body, publicBase(request)));
    }

    @PostMapping("/login")
    public AuthResponse login(@RequestBody LoginRequest body) {
        return auth.login(body);
    }

    @PostMapping("/resend")
    public RegisterResponse resend(@RequestBody ResendRequest body, HttpServletRequest request) {
        return auth.resend(body, publicBase(request));
    }

    /** Confirma o e-mail pelo token e já devolve uma sessão (login automático). */
    @PostMapping("/confirm")
    public AuthResponse confirm(@RequestBody ConfirmRequest body) {
        return auth.confirm(body.token());
    }

    @PostMapping("/logout")
    public Map<String, Object> logout(@RequestHeader(value = "Authorization", required = false) String authorization) {
        sessions.revoke(authorization);
        return Map.of("ok", true);
    }

    private static String publicBase(HttpServletRequest request) {
        return ServletUriComponentsBuilder.fromContextPath(request).build().toUriString();
    }
}
