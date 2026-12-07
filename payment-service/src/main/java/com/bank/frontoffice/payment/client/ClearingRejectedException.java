package com.bank.frontoffice.payment.client;

import com.bank.frontoffice.common.error.BankException;
import com.bank.frontoffice.common.error.ErrorCode;

/**
 * Business rejection from the clearing house (HTTP 4xx). Never retried and never counted
 * as a circuit breaker failure.
 */
public class ClearingRejectedException extends BankException {

    public ClearingRejectedException(String message) {
        super(ErrorCode.PAYMENT_REJECTED, message);
    }
}
