package com.bank.frontoffice.common.events;

import com.bank.frontoffice.common.enums.EventType;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

/**
 * Emitted by payment-service when the clearing house accepted the payment. The
 * transfer can now be completed by account-service.
 */
public record PaymentCompletedEvent(
        UUID eventId,
        UUID transferId,
        UUID paymentId,
        String externalReference,
        BigDecimal amount,
        String currency,
        Instant occurredAt) implements SagaEvent {

    @Override
    public EventType eventType() {
        return EventType.PAYMENT_COMPLETED;
    }

    @Override
    public String sourceService() {
        return "payment-service";
    }
}
