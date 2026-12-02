package com.pythonquest.dto;

public record UserDto(
        Long id,
        String username,
        String email,
        int xp,
        int stars,
        int level,
        boolean confirmed) {
}
