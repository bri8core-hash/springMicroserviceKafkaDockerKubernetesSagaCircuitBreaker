package com.bank.frontoffice.account.web;

import com.bank.frontoffice.account.service.AuthService;
import com.bank.frontoffice.common.api.LoginRequest;
import com.bank.frontoffice.common.api.LoginResponse;
import com.bank.frontoffice.common.api.UserProfile;
import com.bank.frontoffice.common.security.SecurityClaims;
import jakarta.validation.Valid;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/auth")
public class AuthController {

    private final AuthService authService;

    public AuthController(AuthService authService) {
        this.authService = authService;
    }

    @PostMapping("/login")
    public LoginResponse login(@Valid @RequestBody LoginRequest request) {
        return authService.login(request);
    }

    @GetMapping("/me")
    public UserProfile me(@AuthenticationPrincipal Jwt jwt) {
        List<String> roles = jwt.getClaimAsStringList(SecurityClaims.ROLES);
        return new UserProfile(
                jwt.getSubject(),
                jwt.getClaimAsString(SecurityClaims.FULL_NAME),
                roles == null ? List.of() : roles,
                jwt.getClaimAsString(SecurityClaims.CUSTOMER_ID),
                jwt.getExpiresAt() == null ? 0L : jwt.getExpiresAt().getEpochSecond());
    }
}
