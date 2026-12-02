package com.pythonquest.dto;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;

@JsonInclude(JsonInclude.Include.NON_NULL)
public record RegisterResponse(
        boolean ok,
        String email,
        @JsonProperty("confirmation_required") boolean confirmationRequired,
        @JsonProperty("email_sent") boolean emailSent,
        @JsonProperty("dev_confirm_url") String devConfirmUrl,
        @JsonProperty("dev_token") String devToken,
        @JsonProperty("auto_confirmed") Boolean autoConfirmed,
        String token,
        UserDto user) {
}
