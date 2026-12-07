package com.bank.frontoffice.account.client;

import com.fasterxml.jackson.annotation.JsonAlias;

import java.time.Instant;
import java.util.UUID;

/**
 * Read model returned by payment-service and consumed through Feign.
 */
public record PaymentStatusView(
        @JsonAlias("id") UUID paymentId,
        UUID transferId,
        String status,
        String externalReference,
        String failureReason,
        int attempts,
        Instant updatedAt) {
}
