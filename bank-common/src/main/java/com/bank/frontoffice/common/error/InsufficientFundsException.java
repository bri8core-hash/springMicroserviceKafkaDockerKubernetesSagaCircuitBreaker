package com.bank.frontoffice.common.error;

import java.math.BigDecimal;

public class InsufficientFundsException extends BankException {

    public InsufficientFundsException(String accountNumber, BigDecimal requested, BigDecimal available) {
        super(ErrorCode.INSUFFICIENT_FUNDS,
                "Insufficient funds on account %s: requested %s, available %s"
                        .formatted(accountNumber, requested, available));
    }
}
