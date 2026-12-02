package com.pythonquest.controller;

import com.pythonquest.dto.UserResponse;
import com.pythonquest.dto.XpRequest;
import com.pythonquest.service.ProfileService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api")
public class ProfileController {

    private final ProfileService profiles;

    public ProfileController(ProfileService profiles) {
        this.profiles = profiles;
    }

    /** Perfil do jogador logado (XP, estrelas, nível). */
    @GetMapping({"/me", "/profile"})
    public UserResponse me(@RequestHeader(value = "Authorization", required = false) String authorization) {
        return UserResponse.of(profiles.profile(authorization));
    }

    /** Soma o XP de uma tarefa concluída e devolve o perfil atualizado. */
    @PostMapping("/xp")
    public UserResponse addXp(@RequestHeader(value = "Authorization", required = false) String authorization,
                              @RequestBody XpRequest body) {
        return profiles.addXp(authorization, body.amount(), body.source());
    }
}
