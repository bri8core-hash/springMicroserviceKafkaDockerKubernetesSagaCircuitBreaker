package com.bank.frontoffice.payment.client;

import java.math.BigDecimal;

public record ClearingRequest(
        String paymentReference,
        String sourceAccountNumber,
        String targetAccountNumber,
        String targetBankCode,
        String beneficiaryName,
        BigDecimal amount,
        String currency) {
}
