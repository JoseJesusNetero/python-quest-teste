package com.pythonquest.dto;

/** Formato único de erro: o app usa "message" na tela e "field" para marcar o campo. */
public record ErrorResponse(String error, String message, String field) {
}
