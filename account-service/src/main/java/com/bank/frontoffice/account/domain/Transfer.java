package com.bank.frontoffice.account.domain;

import com.bank.frontoffice.common.enums.TransferStatus;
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

@Entity
@Table(name = "transfer", indexes = {
        @Index(name = "ix_transfer_reference", columnList = "reference", unique = true),
        @Index(name = "ix_transfer_source", columnList = "source_account_number"),
        @Index(name = "ix_transfer_status", columnList = "status"),
        @Index(name = "ix_transfer_idempotency", columnList = "idempotency_key", unique = true)
})
public class Transfer extends BaseEntity {

    @Column(name = "reference", nullable = false, length = 40, unique = true)
    private String reference;

    @Column(name = "source_account_id", nullable = false, length = 36)
    private UUID sourceAccountId;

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

    @Column(name = "description", length = 255)
    private String description;

    @Enumerated(EnumType.STRING)
    @Column(name = "status", nullable = false, length = 20)
    private TransferStatus status = TransferStatus.INITIATED;

    @Column(name = "failure_reason", length = 255)
    private String failureReason;

    @Column(name = "payment_id", length = 36)
    private UUID paymentId;

    @Column(name = "external_reference", length = 80)
    private String externalReference;

    @Column(name = "idempotency_key", length = 80)
    private String idempotencyKey;

    @Column(name = "completed_at")
    private Instant completedAt;

    protected Transfer() {
    }

    public Transfer(String reference, UUID sourceAccountId, String sourceAccountNumber, String targetAccountNumber,
                    String targetBankCode, String beneficiaryName, BigDecimal amount, String currency,
                    String description, String idempotencyKey) {
        this.reference = reference;
        this.sourceAccountId = sourceAccountId;
        this.sourceAccountNumber = sourceAccountNumber;
        this.targetAccountNumber = targetAccountNumber;
        this.targetBankCode = targetBankCode;
        this.beneficiaryName = beneficiaryName;
        this.amount = amount;
        this.currency = currency;
        this.description = description;
        this.idempotencyKey = idempotencyKey;
        this.status = TransferStatus.INITIATED;
    }

    public void markDebited() {
        requireStatus(TransferStatus.INITIATED);
        this.status = TransferStatus.DEBITED;
        touch();
    }

    public void markCompleted(UUID paymentId, String externalReference) {
        requireStatus(TransferStatus.DEBITED, TransferStatus.COMPLETED);
        this.status = TransferStatus.COMPLETED;
        this.paymentId = paymentId;
        this.externalReference = externalReference;
        this.completedAt = Instant.now();
        touch();
    }

    public void markCompensating(String reason) {
        requireStatus(TransferStatus.DEBITED);
        this.status = TransferStatus.COMPENSATING;
        this.failureReason = reason;
        touch();
    }

    public void markCompensated() {
        requireStatus(TransferStatus.COMPENSATING);
        this.status = TransferStatus.COMPENSATED;
        this.completedAt = Instant.now();
        touch();
    }

    public void markFailed(String reason) {
        if (status == TransferStatus.COMPLETED || status == TransferStatus.COMPENSATED) {
            throw new BankException(ErrorCode.INVALID_TRANSFER_STATE,
                    "Transfer %s is already %s".formatted(reference, status));
        }
        this.status = TransferStatus.FAILED;
        this.failureReason = reason;
        touch();
    }

    private void requireStatus(TransferStatus... allowed) {
        for (TransferStatus candidate : allowed) {
            if (status == candidate) {
                return;
            }
        }
        throw new BankException(ErrorCode.INVALID_TRANSFER_STATE,
                "Transfer %s is %s; expected one of %s".formatted(reference, status, java.util.Arrays.toString(allowed)));
    }

    public String getReference() {
        return reference;
    }

    public UUID getSourceAccountId() {
        return sourceAccountId;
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

    public String getDescription() {
        return description;
    }

    public TransferStatus getStatus() {
        return status;
    }

    public String getFailureReason() {
        return failureReason;
    }

    public UUID getPaymentId() {
        return paymentId;
    }

    public String getExternalReference() {
        return externalReference;
    }

    public String getIdempotencyKey() {
        return idempotencyKey;
    }

    public Instant getCompletedAt() {
        return completedAt;
    }
}
