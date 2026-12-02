package com.pythonquest.mapper;

import com.pythonquest.dto.UserDto;
import com.pythonquest.model.UserAccount;
import org.springframework.stereotype.Component;

@Component
public class UserMapper {

    public UserDto toDto(UserAccount user) {
        return new UserDto(
                user.getId(),
                user.getUsername(),
                user.getEmail(),
                user.getXp(),
                user.getStars(),
                user.getLevel(),
                user.isConfirmed());
    }
}
