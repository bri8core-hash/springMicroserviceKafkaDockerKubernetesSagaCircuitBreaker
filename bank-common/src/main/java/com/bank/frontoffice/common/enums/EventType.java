package com.bank.frontoffice.common.enums;

/**
 * Types of messages exchanged on the SAGA topic. The type travels in a Kafka header so
 * consumers can deserialize without relying on polymorphic JSON.
 */
public enum EventType {
    FUNDS_DEBITED,
    PAYMENT_COMPLETED,
    PAYMENT_FAILED,
    TRANSFER_COMPLETED,
    TRANSFER_COMPENSATED
}
