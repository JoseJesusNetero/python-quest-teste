package com.pythonquest.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.annotation.JsonProperty;

@JsonIgnoreProperties(ignoreUnknown = true)
public record ResendRequest(String email, @JsonProperty("redirect_to") String redirectTo) {
}
