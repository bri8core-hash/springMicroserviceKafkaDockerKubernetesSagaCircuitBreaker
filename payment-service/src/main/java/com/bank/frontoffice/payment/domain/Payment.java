package com.bank.frontoffice.payment.domain;

import com.bank.frontoffice.common.enums.PaymentStatus;
import com.bank.frontoffice.common.events.FundsDebitedEvent;
import com.bank.frontoffice.common.error.BankException;
import com.bank.frontoffice.common.error.ErrorCode;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Index;
import jakarta.persistence.Table;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

/**
 * Payment aggregate. One row per FUNDS_DEBITED event (transfer_id is unique), which is
 * the primary idempotency guard of the payment side of the SAGA.
 */
@Entity
@Table(name = "payment", indexes = {
        @Index(name = "ix_payment_transfer", columnList = "transfer_id", unique = true),
        @Index(name = "ix_payment_status", columnList = "status"),
        @Index(name = "ix_payment_due", columnList = "status, next_attempt_at")
})
public class Payment extends BaseEntity {

    @Column(name = "transfer_id", nullable = false, length = 36, unique = true)
    private UUID transferId;

    @Column(name = "transfer_reference", nullable = false, length = 40)
    private String transferReference;

    @Column(name = "source_account_number", nullable = false, length = 20)
    private String sourceAccountNumber;

    @Column(name = "target_account_number", nullable = false, length = 20)
    private String targetAccountNumber;

    @Column(name = "target_bank_code", nullable = false, length = 11)
    private String targetBankCode;

    @Column(name = "beneficiary_name", nullable = false, length = 140)
    private String beneficiaryName;

    @Column(name = "amount", nullable = false, precision = 19, scale = 2)
    private BigDecimal amount;

    @Column(name = "currency", nullable = false, length = 3)
    private String currency;

    @Enumerated(EnumType.STRING)
    @Column(name = "status", nullable = false, length = 20)
    private PaymentStatus status = PaymentStatus.PENDING;

    @Column(name = "attempts", nullable = false)
    private int attempts;

    @Column(name = "next_attempt_at")
    private Instant nextAttemptAt;

    @Column(name = "external_reference", length = 80)
    private String externalReference;

    @Column(name = "failure_reason", length = 255)
    private String failureReason;

    @Column(name = "processed_at")
    private Instant processedAt;

    protected Payment() {
    }

    public Payment(FundsDebitedEvent event) {
        this.transferId = event.transferId();
        this.transferReference = event.transferReference();
        this.sourceAccountNumber = event.sourceAccountNumber();
        this.targetAccountNumber = event.targetAccountNumber();
        this.targetBankCode = event.targetBankCode();
        this.beneficiaryName = event.beneficiaryName();
        this.amount = event.amount();
        this.currency = event.currency();
        this.status = PaymentStatus.PENDING;
        this.nextAttemptAt = Instant.now();
    }

    public void beginAttempt() {
        if (status != PaymentStatus.PENDING) {
            throw new BankException(ErrorCode.INVALID_TRANSFER_STATE,
                    "Payment %s is %s and cannot be attempted".formatted(getId(), status));
        }
        this.status = PaymentStatus.PROCESSING;
        this.attempts++;
        this.nextAttemptAt = null;
        touch();
    }

    public void markSuccess(String clearingReference) {
        this.status = PaymentStatus.SUCCESS;
        this.externalReference = clearingReference;
        this.failureReason = null;
        this.nextAttemptAt = null;
        this.processedAt = Instant.now();
        touch();
    }

    public void scheduleRetry(String reason, Instant nextAttemptAt) {
        this.status = PaymentStatus.PENDING;
        this.failureReason = truncate(reason);
        this.nextAttemptAt = nextAttemptAt;
        touch();
    }

    public void markFailed(String reason) {
        this.status = PaymentStatus.FAILED;
        this.failureReason = truncate(reason);
        this.nextAttemptAt = null;
        this.processedAt = Instant.now();
        touch();
    }

    public void recoverStuckAttempt() {
        if (status == PaymentStatus.PROCESSING) {
            this.status = PaymentStatus.PENDING;
            this.nextAttemptAt = Instant.now();
            touch();
        }
    }

    public boolean hasAttemptsLeft(int maxAttempts) {
        return attempts < maxAttempts;
    }

    private static String truncate(String reason) {
        if (reason == null) {
            return null;
        }
        return reason.length() <= 255 ? reason : reason.substring(0, 255);
    }

    public UUID getTransferId() {
        return transferId;
    }

    public String getTransferReference() {
        return transferReference;
    }

    public String getSourceAccountNumber() {
        return sourceAccountNumber;
    }

    public String getTargetAccountNumber() {
        return targetAccountNumber;
    }

    public String getTargetBankCode() {
        return targetBankCode;
    }

    public String getBeneficiaryName() {
        return beneficiaryName;
    }

    public BigDecimal getAmount() {
        return amount;
    }

    public String getCurrency() {
        return currency;
    }

    public PaymentStatus getStatus() {
        return status;
    }

    public int getAttempts() {
        return attempts;
    }

    public Instant getNextAttemptAt() {
        return nextAttemptAt;
    }

    public String getExternalReference() {
        return externalReference;
    }

    public String getFailureReason() {
        return failureReason;
    }

    public Instant getProcessedAt() {
        return processedAt;
    }
}
