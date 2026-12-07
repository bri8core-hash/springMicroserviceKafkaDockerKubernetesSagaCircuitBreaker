package com.bank.frontoffice.account.service;

import com.bank.frontoffice.account.domain.AppUser;
import com.bank.frontoffice.account.repository.AppUserRepository;
import com.bank.frontoffice.common.api.LoginRequest;
import com.bank.frontoffice.common.api.LoginResponse;
import com.bank.frontoffice.common.error.BankException;
import com.bank.frontoffice.common.error.ErrorCode;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.List;

@Service
public class AuthService {

    private static final String GENERIC_LOGIN_FAILURE = "Invalid username or password";

    private final AppUserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final JwtTokenService tokenService;

    public AuthService(AppUserRepository userRepository, PasswordEncoder passwordEncoder,
                       JwtTokenService tokenService) {
        this.userRepository = userRepository;
        this.passwordEncoder = passwordEncoder;
        this.tokenService = tokenService;
    }

    @Transactional
    public LoginResponse login(LoginRequest request) {
        AppUser user = userRepository.findByUsername(request.username().trim())
                .orElseThrow(() -> new BankException(ErrorCode.INVALID_CREDENTIALS, GENERIC_LOGIN_FAILURE));

        if (!user.isEnabled() || !passwordEncoder.matches(request.password(), user.getPasswordHash())) {
            throw new BankException(ErrorCode.INVALID_CREDENTIALS, GENERIC_LOGIN_FAILURE);
        }

        user.recordLogin();
        JwtTokenService.IssuedToken issued = tokenService.issue(user);

        return new LoginResponse(
                issued.token(),
                "Bearer",
                tokenService.getTtlSeconds(),
                user.getUsername(),
                user.getFullName(),
                List.of(user.getRole().name()),
                user.getCustomerId() == null ? null : user.getCustomerId().toString());
    }

    @Transactional(readOnly = true)
    public AppUser requireUser(String username) {
        return userRepository.findByUsername(username)
                .orElseThrow(() -> new BankException(ErrorCode.UNAUTHENTICATED, "Unknown user"));
    }
}
