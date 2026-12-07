package com.bank.frontoffice.common.error;

/**
 * Base class for all expected business failures. Anything that extends this class is
 * translated into a structured {@link com.bank.frontoffice.common.api.ApiError} by the
 * service level {@code GlobalExceptionHandler}.
 */
public class BankException extends RuntimeException {

    private final ErrorCode errorCode;

    public BankException(ErrorCode errorCode, String message) {
        super(message);
        this.errorCode = errorCode;
    }

    public BankException(ErrorCode errorCode, String message, Throwable cause) {
        super(message, cause);
        this.errorCode = errorCode;
    }

    public ErrorCode getErrorCode() {
        return errorCode;
    }

    public String code() {
        return errorCode.code();
    }

    public int httpStatus() {
        return errorCode.httpStatus();
    }
}
