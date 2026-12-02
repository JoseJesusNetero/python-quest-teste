package com.pythonquest.dto;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;

/**
 * @param amount quantidade de XP da tarefa concluída
 * @param source identificador da lição (ex.: "lesson1"); o mesmo source só rende XP uma vez
 */
@JsonIgnoreProperties(ignoreUnknown = true)
public record XpRequest(Integer amount, String source) {
}
