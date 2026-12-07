package com.bank.frontoffice.common.api;

import java.util.List;

public record LoginResponse(
        String accessToken,
        String tokenType,
        long expiresInSeconds,
        String username,
        String fullName,
        List<String> roles,
        String customerId) {
}
