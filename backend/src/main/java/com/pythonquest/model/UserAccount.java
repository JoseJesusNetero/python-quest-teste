package com.pythonquest.model;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.time.Instant;

/** Conta + perfil do jogador (XP, estrelas e nível ficam na mesma linha). */
@Entity
@Table(name = "users")
public class UserAccount {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, unique = true, length = 254)
    private String email;

    @Column(nullable = false, length = 40)
    private String username;

    /** Nome de usuário em minúsculas: garante unicidade sem diferenciar maiúsculas. */
    @Column(name = "username_key", nullable = false, unique = true, length = 40)
    private String usernameKey;

    @Column(name = "password_hash", nullable = false, length = 100)
    private String passwordHash;

    @Column(nullable = false)
    private boolean confirmed;

    @Column(nullable = false)
    private int xp;

    @Column(nullable = false)
    private int stars;

    @Column(name = "player_level", nullable = false)
    private int level = 1;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt = Instant.now();

    @Column(name = "updated_at", nullable = false)
    private Instant updatedAt = Instant.now();

    protected UserAccount() {
    }

    public UserAccount(String email, String username, String passwordHash) {
        this.email = email;
        this.username = username;
        this.usernameKey = username.toLowerCase(java.util.Locale.ROOT);
        this.passwordHash = passwordHash;
    }

    public Long getId() { return id; }
    public String getEmail() { return email; }
    public String getUsername() { return username; }
    public String getUsernameKey() { return usernameKey; }
    public String getPasswordHash() { return passwordHash; }
    public boolean isConfirmed() { return confirmed; }
    public int getXp() { return xp; }
    public int getStars() { return stars; }
    public int getLevel() { return level; }
    public Instant getCreatedAt() { return createdAt; }
    public Instant getUpdatedAt() { return updatedAt; }

    public void setConfirmed(boolean confirmed) {
        this.confirmed = confirmed;
        touch();
    }

    public void setXp(int xp) { this.xp = xp; touch(); }
    public void setStars(int stars) { this.stars = stars; touch(); }
    public void setLevel(int level) { this.level = level; touch(); }

    private void touch() {
        this.updatedAt = Instant.now();
    }
}
