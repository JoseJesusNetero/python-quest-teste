package com.pythonquest.dto;

import com.fasterxml.jackson.annotation.JsonInclude;

/** Perfil do jogador. "awarded" só aparece na resposta de /api/xp. */
@JsonInclude(JsonInclude.Include.NON_NULL)
public record UserResponse(UserDto user, Boolean awarded) {

    public static UserResponse of(UserDto user) {
        return new UserResponse(user, null);
    }
}
