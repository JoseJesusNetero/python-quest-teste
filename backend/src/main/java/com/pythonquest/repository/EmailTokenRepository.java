package com.pythonquest.repository;

import com.pythonquest.model.EmailToken;
import java.time.Instant;
import org.springframework.data.jpa.repository.JpaRepository;

public interface EmailTokenRepository extends JpaRepository<EmailToken, String> {

    void deleteByExpiresAtBefore(Instant limit);
}
