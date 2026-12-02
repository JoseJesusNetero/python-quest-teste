package com.pythonquest.repository;

import com.pythonquest.model.AuthSession;
import java.time.Instant;
import org.springframework.data.jpa.repository.JpaRepository;

public interface AuthSessionRepository extends JpaRepository<AuthSession, String> {

    void deleteByExpiresAtBefore(Instant limit);
}
