package com.bank.frontoffice.common.events;

import com.bank.frontoffice.common.enums.EventType;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

/**
 * Emitted by account-service after the source account has been debited and the debit
 * ledger entry has been committed. This is the "do" step of the SAGA.
 */
public record FundsDebitedEvent(
        UUID eventId,
        UUID transferId,
        String sourceAccountNumber,
        String targetAccountNumber,
        String targetBankCode,
        String beneficiaryName,
        BigDecimal amount,
        String currency,
        String transferReference,
        Instant occurredAt) implements SagaEvent {

    @Override
    public EventType eventType() {
        return EventType.FUNDS_DEBITED;
    }

    @Override
    public String sourceService() {
        return "account-service";
    }
}
