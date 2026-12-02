package com.pythonquest.controller;

import com.pythonquest.exception.ApiException;
import com.pythonquest.service.AuthService;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseBody;
import org.springframework.web.util.HtmlUtils;

/** Página simples para o link do e-mail (funciona mesmo com o app fechado). */
@Controller
public class ConfirmPageController {

    private final AuthService auth;

    public ConfirmPageController(AuthService auth) {
        this.auth = auth;
    }

    @GetMapping(value = "/confirm", produces = "text/html;charset=UTF-8")
    @ResponseBody
    public String confirm(@RequestParam(value = "token", defaultValue = "") String token) {
        String title;
        String message;
        try {
            auth.consumeToken(token);
            title = "E-mail confirmado!";
            message = "Volte ao Python Quest e toque em “Já confirmei, entrar”.";
        } catch (ApiException e) {
            title = "Não foi possível confirmar";
            message = e.getMessage();
        }
        return "<!doctype html><meta charset='utf-8'>"
                + "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                + "<body style='margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;"
                + "background:#0A192F;color:#fff;font-family:sans-serif;text-align:center;padding:24px'>"
                + "<div><h1 style='color:#FFD34E'>" + HtmlUtils.htmlEscape(title) + "</h1><p>"
                + HtmlUtils.htmlEscape(message) + "</p></div></body>";
    }
}
