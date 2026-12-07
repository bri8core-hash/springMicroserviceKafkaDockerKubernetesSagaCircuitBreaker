package com.bank.frontoffice.payment.client;

import com.bank.frontoffice.common.error.ExternalServiceException;

/**
 * Transient failure of the clearing house (5xx, timeout, connection reset, open circuit).
 */
public class ClearingUnavailableException extends ExternalServiceException {

    public ClearingUnavailableException(String message) {
        super(message);
    }

    public ClearingUnavailableException(String message, Throwable cause) {
        super(message, cause);
    }
}
