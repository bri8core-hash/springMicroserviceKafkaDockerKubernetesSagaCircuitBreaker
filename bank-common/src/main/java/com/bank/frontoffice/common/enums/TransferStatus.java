package com.bank.frontoffice.common.enums;

/**
 * SAGA state of a fund transfer.
 *
 * <pre>
 * INITIATED --(debit ok)--> DEBITED --(payment completed)--> COMPLETED
 *                               |
 *                               +----(payment failed)----> COMPENSATING --> COMPENSATED
 * INITIATED --(debit rejected)--> FAILED
 * </pre>
 */
public enum TransferStatus {
    INITIATED,
    DEBITED,
    COMPLETED,
    COMPENSATING,
    COMPENSATED,
    FAILED
}
