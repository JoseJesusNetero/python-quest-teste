package com.pythonquest.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;

@JsonIgnoreProperties(ignoreUnknown = true)
public record RegisterRequest(
        String username,
        String email,
        String password,
        @JsonProperty("confirm_password") String confirmPassword,
        @JsonProperty("redirect_to") String redirectTo) {
}
