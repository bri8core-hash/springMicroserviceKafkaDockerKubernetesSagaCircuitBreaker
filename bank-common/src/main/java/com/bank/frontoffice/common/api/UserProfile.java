package com.bank.frontoffice.common.api;

import java.util.List;

public record UserProfile(
        String username,
        String fullName,
        List<String> roles,
        String customerId,
        long expiresAtEpochSeconds) {
}
