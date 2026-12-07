package com.bank.frontoffice.common.events;

import com.bank.frontoffice.common.enums.EventType;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

/**
 * Emitted by payment-service when the payment can never succeed. account-service reacts
 * with the compensating action (re-credit the source account).
 */
public record PaymentFailedEvent(
        UUID eventId,
        UUID transferId,
        UUID paymentId,
        BigDecimal amount,
        String currency,
        String reason,
        boolean retryable,
        Instant occurredAt) implements SagaEvent {

    @Override
    public EventType eventType() {
        return EventType.PAYMENT_FAILED;
    }

    @Override
    public String sourceService() {
        return "payment-service";
    }
}
