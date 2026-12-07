package com.bank.frontoffice.clearing.web;

import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;

import java.math.BigDecimal;

/**
 * Mirrors the payload payment-service sends. Kept local to the simulator on purpose:
 * the simulator represents a third party with its own contract.
 */
public record ClearingPaymentRequest(
        @NotBlank @Size(max = 40) String paymentReference,
        @NotBlank @Size(max = 20) String sourceAccountNumber,
        @NotBlank @Size(max = 20) String targetAccountNumber,
        @NotBlank @Size(max = 11) String targetBankCode,
        @NotBlank @Size(max = 140) String beneficiaryName,
        @NotNull @DecimalMin("0.01") BigDecimal amount,
        @NotBlank @Pattern(regexp = "[A-Z]{3}") String currency) {
}
