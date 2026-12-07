package com.bank.frontoffice.common.error;

/**
 * Raised when a downstream dependency (e.g. the clearing house) is unavailable or the
 * circuit breaker is open. Always treated as a transient failure by the SAGA.
 */
public class ExternalServiceException extends BankException {

    public ExternalServiceException(String message) {
        super(ErrorCode.EXTERNAL_SERVICE_ERROR, message);
    }

    public ExternalServiceException(String message, Throwable cause) {
        super(ErrorCode.EXTERNAL_SERVICE_ERROR, message, cause);
    }
}
