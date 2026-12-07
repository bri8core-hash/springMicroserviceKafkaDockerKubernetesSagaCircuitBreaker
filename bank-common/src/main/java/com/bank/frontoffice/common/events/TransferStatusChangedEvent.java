package com.bank.frontoffice.common.events;

import com.bank.frontoffice.common.enums.EventType;
import com.bank.frontoffice.common.enums.TransferStatus;

import java.time.Instant;
import java.util.UUID;

/**
 * Terminal (or compensating) transfer state change. Not consumed by the MVP flow itself
 * but published for notifications, audit projections and future consumers.
 */
public record TransferStatusChangedEvent(
        UUID eventId,
        UUID transferId,
        String transferReference,
        TransferStatus status,
        String reason,
        Instant occurredAt) implements SagaEvent {

    @Override
    public EventType eventType() {
        return switch (status) {
            case COMPLETED -> EventType.TRANSFER_COMPLETED;
            case COMPENSATED, COMPENSATING -> EventType.TRANSFER_COMPENSATED;
            default -> throw new IllegalStateException("Not a terminal transfer status: " + status);
        };
    }

    @Override
    public String sourceService() {
        return "account-service";
    }
}
