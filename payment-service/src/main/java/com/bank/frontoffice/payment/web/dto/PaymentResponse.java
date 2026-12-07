package com.bank.frontoffice.payment.web.dto;

import com.bank.frontoffice.common.enums.PaymentStatus;
import com.bank.frontoffice.payment.domain.Payment;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

public record PaymentResponse(
        UUID id,
        UUID transferId,
        String transferReference,
        String sourceAccountNumber,
        String targetAccountNumber,
        String targetBankCode,
        String beneficiaryName,
        BigDecimal amount,
        String currency,
        PaymentStatus status,
        int attempts,
        Instant nextAttemptAt,
        String externalReference,
        String failureReason,
        Instant createdAt,
        Instant updatedAt,
        Instant processedAt) {

    public static PaymentResponse from(Payment payment) {
        return new PaymentResponse(
                payment.getId(),
                payment.getTransferId(),
                payment.getTransferReference(),
                payment.getSourceAccountNumber(),
                payment.getTargetAccountNumber(),
                payment.getTargetBankCode(),
                payment.getBeneficiaryName(),
                payment.getAmount(),
                payment.getCurrency(),
                payment.getStatus(),
                payment.getAttempts(),
                payment.getNextAttemptAt(),
                payment.getExternalReference(),
                payment.getFailureReason(),
                payment.getCreatedAt(),
                payment.getUpdatedAt(),
                payment.getProcessedAt());
    }
}
