package com.bank.frontoffice.account.web.dto;

import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Digits;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

import java.math.BigDecimal;

public record CreateTransferRequest(
        @NotBlank(message = "sourceAccountNumber is required")
        @Pattern(regexp = "^[0-9]{10,20}$", message = "sourceAccountNumber must be 10 to 20 digits")
        String sourceAccountNumber,

        @NotBlank(message = "targetAccountNumber is required")
        @Pattern(regexp = "^[0-9]{10,20}$", message = "targetAccountNumber must be 10 to 20 digits")
        String targetAccountNumber,

        @NotBlank(message = "targetBankCode is required")
        @Pattern(regexp = "^[A-Z0-9]{3,11}$", message = "targetBankCode must be 3 to 11 upper case letters or digits")
        String targetBankCode,

        @NotBlank(message = "beneficiaryName is required")
        @Size(min = 2, max = 140, message = "beneficiaryName must be between 2 and 140 characters")
        String beneficiaryName,

        @NotNull(message = "amount is required")
        @DecimalMin(value = "0.01", message = "amount must be greater than zero")
        @Digits(integer = 17, fraction = 2, message = "amount can have at most 2 decimals")
        BigDecimal amount,

        @NotBlank(message = "currency is required")
        @Pattern(regexp = "^[A-Z]{3}$", message = "currency must be a 3 letter ISO code, e.g. INR")
        String currency,

        @Size(max = 255, message = "description must not exceed 255 characters")
        String description) {
}
