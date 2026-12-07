package com.bank.frontoffice.account.web.dto;

import com.bank.frontoffice.account.domain.AccountTransaction;
import com.bank.frontoffice.common.enums.TransactionType;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

public record TransactionResponse(
        UUID id,
        TransactionType type,
        BigDecimal amount,
        BigDecimal balanceAfter,
        String reference,
        String description,
        UUID transferId,
        Instant createdAt) {

    public static TransactionResponse from(AccountTransaction transaction) {
        return new TransactionResponse(
                transaction.getId(),
                transaction.getType(),
                transaction.getAmount(),
                transaction.getBalanceAfter(),
                transaction.getReference(),
                transaction.getDescription(),
                transaction.getTransferId(),
                transaction.getCreatedAt());
    }
}
