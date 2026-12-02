package com.pythonquest.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.Instant;

/** Histórico de XP ganho (uma linha por lição concluída). */
@Entity
@Table(name = "xp_events")
public class XpEvent {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(name = "user_id", nullable = false)
    private Long userId;

    @Column(nullable = false)
    private int amount;

    @Column(length = 60)
    private String source;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt = Instant.now();

    protected XpEvent() {
    }

    public XpEvent(Long userId, int amount, String source) {
        this.userId = userId;
        this.amount = amount;
        this.source = source;
    }

    public Long getId() { return id; }
    public Long getUserId() { return userId; }
    public int getAmount() { return amount; }
    public String getSource() { return source; }
    public Instant getCreatedAt() { return createdAt; }
}
