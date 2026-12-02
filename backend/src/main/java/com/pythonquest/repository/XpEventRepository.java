package com.pythonquest.repository;

import com.pythonquest.model.XpEvent;
import org.springframework.data.jpa.repository.JpaRepository;

public interface XpEventRepository extends JpaRepository<XpEvent, Long> {

    boolean existsByUserIdAndSource(Long userId, String source);
}
