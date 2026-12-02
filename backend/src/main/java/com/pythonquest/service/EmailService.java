package com.pythonquest.service;

import java.util.Properties;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.mail.SimpleMailMessage;
import org.springframework.mail.javamail.JavaMailSenderImpl;
import org.springframework.stereotype.Service;

/**
 * Envia e-mails por SMTP quando SMTP_HOST está definido. Sem SMTP nada trava:
 * o AuthService usa o modo local (link no terminal + botão de teste no app).
 */
@Service
public class EmailService {

    private static final Logger log = LoggerFactory.getLogger(EmailService.class);

    private final String host;
    private final int port;
    private final String user;
    private final String password;
    private final String from;

    public EmailService(@Value("${pythonquest.mail.host:}") String host,
                        @Value("${pythonquest.mail.port:587}") int port,
                        @Value("${pythonquest.mail.user:}") String user,
                        @Value("${pythonquest.mail.password:}") String password,
                        @Value("${pythonquest.mail.from:no-reply@pythonquest.local}") String from) {
        this.host = host == null ? "" : host.trim();
        this.port = port;
        this.user = user == null ? "" : user.trim();
        this.password = password == null ? "" : password;
        this.from = from;
    }

    public boolean isConfigured() {
        return !host.isEmpty();
    }

    /** @return true se o e-mail foi entregue ao servidor SMTP; false se não há SMTP ou ele falhou. */
    public boolean send(String to, String subject, String text) {
        if (!isConfigured()) {
            return false;
        }
        try {
            JavaMailSenderImpl sender = new JavaMailSenderImpl();
            sender.setHost(host);
            sender.setPort(port);
            sender.setDefaultEncoding("UTF-8");
            Properties props = sender.getJavaMailProperties();
            props.put("mail.smtp.connectiontimeout", "8000");
            props.put("mail.smtp.timeout", "8000");
            props.put("mail.smtp.writetimeout", "8000");
            if (port == 465) {
                props.put("mail.smtp.ssl.enable", "true");
            } else {
                props.put("mail.smtp.starttls.enable", "true");
            }
            if (!user.isEmpty()) {
                sender.setUsername(user);
                sender.setPassword(password);
                props.put("mail.smtp.auth", "true");
            }
            SimpleMailMessage message = new SimpleMailMessage();
            message.setFrom(from);
            message.setTo(to);
            message.setSubject(subject);
            message.setText(text);
            sender.send(message);
            return true;
        } catch (Exception e) {
            log.warn("SMTP falhou ({}); usando o modo de teste local.", e.getMessage());
            return false;
        }
    }
}
