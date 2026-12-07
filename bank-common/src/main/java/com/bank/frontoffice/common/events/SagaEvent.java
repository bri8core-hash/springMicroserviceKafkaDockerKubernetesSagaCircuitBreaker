package com.bank.frontoffice.common.events;

import com.bank.frontoffice.common.enums.EventType;

import java.time.Instant;
import java.util.UUID;

/**
 * Common contract for every SAGA message. Event ids make consumers idempotent.
 */
public sealed interface SagaEvent
        permits FundsDebitedEvent, PaymentCompletedEvent, PaymentFailedEvent, TransferStatusChangedEvent {

    UUID eventId();

    UUID transferId();

    Instant occurredAt();

    EventType eventType();

    String sourceService();
}
