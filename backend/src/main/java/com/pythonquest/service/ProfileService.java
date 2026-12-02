package com.pythonquest.service;

import com.pythonquest.dto.UserDto;
import com.pythonquest.dto.UserResponse;
import com.pythonquest.exception.ApiException;
import com.pythonquest.mapper.UserMapper;
import com.pythonquest.model.UserAccount;
import com.pythonquest.model.XpEvent;
import com.pythonquest.repository.UserRepository;
import com.pythonquest.repository.XpEventRepository;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class ProfileService {

    private static final int MAX_XP_PER_CALL = 1000;

    private final UserRepository users;
    private final XpEventRepository events;
    private final SessionService sessions;
    private final UserMapper mapper;
    private final int xpPerLevel;

    public ProfileService(UserRepository users, XpEventRepository events, SessionService sessions,
                          UserMapper mapper, @Value("${pythonquest.xp-per-level:500}") int xpPerLevel) {
        this.users = users;
        this.events = events;
        this.sessions = sessions;
        this.mapper = mapper;
        this.xpPerLevel = xpPerLevel;
    }

    @Transactional(readOnly = true)
    public UserDto profile(String authorization) {
        return mapper.toDto(sessions.requireUser(authorization));
    }

    /**
     * Soma o XP de uma tarefa concluída. Com "source" (ex.: lesson1) a mesma lição só rende XP
     * uma vez; "awarded" avisa o app se o XP foi somado agora.
     */
    @Transactional
    public UserResponse addXp(String authorization, Integer amount, String source) {
        UserAccount current = sessions.requireUser(authorization);
        if (amount == null || amount < 1 || amount > MAX_XP_PER_CALL) {
            throw new ApiException(HttpStatus.BAD_REQUEST, "invalid_amount", "Quantidade de XP inválida.");
        }
        String key = source == null || source.isBlank() ? null : truncate(source.trim(), 60);

        UserAccount user = users.findForUpdate(current.getId()).orElseThrow(() ->
                new ApiException(HttpStatus.NOT_FOUND, "user_not_found", "Conta não encontrada."));

        if (key != null && events.existsByUserIdAndSource(user.getId(), key)) {
            return new UserResponse(mapper.toDto(user), false);
        }

        int xp = user.getXp() + amount;
        user.setXp(xp);
        user.setStars(user.getStars() + 1);
        user.setLevel(xp / xpPerLevel + 1);
        users.save(user);
        events.save(new XpEvent(user.getId(), amount, key));
        return new UserResponse(mapper.toDto(user), true);
    }

    private static String truncate(String value, int max) {
        return value.length() <= max ? value : value.substring(0, max);
    }
}
