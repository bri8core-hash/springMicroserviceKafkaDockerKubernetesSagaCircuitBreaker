package com.bank.frontoffice.account.web.dto;

import com.bank.frontoffice.account.domain.BankAccount;
import com.bank.frontoffice.common.enums.AccountStatus;
import com.bank.frontoffice.common.enums.AccountType;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

public record AccountResponse(
        UUID id,
        String accountNumber,
        UUID customerId,
        String customerName,
        AccountType accountType,
        AccountStatus status,
        String currency,
        BigDecimal balance,
        BigDecimal dailyTransferLimit,
        Instant openedAt) {

    public static AccountResponse from(BankAccount account, String customerName) {
        return new AccountResponse(
                account.getId(),
                account.getAccountNumber(),
                account.getCustomerId(),
                customerName,
                account.getType(),
                account.getStatus(),
                account.getCurrency(),
                account.getBalance(),
                account.getDailyTransferLimit(),
                account.getCreatedAt());
    }
}
