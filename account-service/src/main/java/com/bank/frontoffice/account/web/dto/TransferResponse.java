package com.bank.frontoffice.account.web.dto;

import com.bank.frontoffice.account.domain.Transfer;
import com.bank.frontoffice.common.enums.TransferStatus;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

public record TransferResponse(
        UUID id,
        String reference,
        String sourceAccountNumber,
        String targetAccountNumber,
        String targetBankCode,
        String beneficiaryName,
        BigDecimal amount,
        String currency,
        String description,
        TransferStatus status,
        String failureReason,
        UUID paymentId,
        String externalReference,
        Instant createdAt,
        Instant updatedAt,
        Instant completedAt) {

    public static TransferResponse from(Transfer transfer) {
        return new TransferResponse(
                transfer.getId(),
                transfer.getReference(),
                transfer.getSourceAccountNumber(),
                transfer.getTargetAccountNumber(),
                transfer.getTargetBankCode(),
                transfer.getBeneficiaryName(),
                transfer.getAmount(),
                transfer.getCurrency(),
                transfer.getDescription(),
                transfer.getStatus(),
                transfer.getFailureReason(),
                transfer.getPaymentId(),
                transfer.getExternalReference(),
                transfer.getCreatedAt(),
                transfer.getUpdatedAt(),
                transfer.getCompletedAt());
    }
}
