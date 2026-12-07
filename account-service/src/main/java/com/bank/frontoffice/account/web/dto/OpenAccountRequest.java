package com.bank.frontoffice.account.web.dto;

import com.bank.frontoffice.common.enums.AccountType;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Digits;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;

import java.math.BigDecimal;
import java.util.UUID;

public record OpenAccountRequest(
        @NotNull(message = "customerId is required")
        UUID customerId,

        @NotNull(message = "accountType is required")
        AccountType accountType,

        @Pattern(regexp = "^[A-Z]{3}$", message = "currency must be a 3 letter ISO code, e.g. INR")
        String currency,

        @NotNull(message = "openingDeposit is required")
        @DecimalMin(value = "0.00", message = "openingDeposit cannot be negative")
        @Digits(integer = 17, fraction = 2, message = "openingDeposit can have at most 2 decimals")
        BigDecimal openingDeposit,

        @DecimalMin(value = "1.00", message = "dailyTransferLimit must be at least 1.00")
        @Digits(integer = 17, fraction = 2)
        BigDecimal dailyTransferLimit) {
}
