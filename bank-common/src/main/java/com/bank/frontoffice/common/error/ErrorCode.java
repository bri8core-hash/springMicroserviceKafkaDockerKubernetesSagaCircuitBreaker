package com.bank.frontoffice.common.error;

/**
 * Stable application error codes. The numeric HTTP status is carried alongside so
 * the same error can be rendered consistently by the resource servers and the gateway.
 */
public enum ErrorCode {

    VALIDATION_FAILED("VALIDATION_FAILED", 400),
    INVALID_CREDENTIALS("INVALID_CREDENTIALS", 401),
    UNAUTHENTICATED("UNAUTHENTICATED", 401),
    ACCESS_DENIED("ACCESS_DENIED", 403),
    RESOURCE_NOT_FOUND("RESOURCE_NOT_FOUND", 404),
    DUPLICATE_RESOURCE("DUPLICATE_RESOURCE", 409),
    ACCOUNT_NOT_ACTIVE("ACCOUNT_NOT_ACTIVE", 409),
    INVALID_TRANSFER_STATE("INVALID_TRANSFER_STATE", 409),
    IDEMPOTENCY_CONFLICT("IDEMPOTENCY_CONFLICT", 409),
    INSUFFICIENT_FUNDS("INSUFFICIENT_FUNDS", 422),
    CURRENCY_MISMATCH("CURRENCY_MISMATCH", 422),
    LIMIT_EXCEEDED("LIMIT_EXCEEDED", 422),
    PAYMENT_REJECTED("PAYMENT_REJECTED", 422),
    EXTERNAL_SERVICE_ERROR("EXTERNAL_SERVICE_ERROR", 502),
    SERVICE_UNAVAILABLE("SERVICE_UNAVAILABLE", 503),
    CIRCUIT_OPEN("CIRCUIT_OPEN", 503),
    INTERNAL_ERROR("INTERNAL_ERROR", 500);

    private final String code;
    private final int httpStatus;

    ErrorCode(String code, int httpStatus) {
        this.code = code;
        this.httpStatus = httpStatus;
    }

    public String code() {
        return code;
    }

    public int httpStatus() {
        return httpStatus;
    }
}
