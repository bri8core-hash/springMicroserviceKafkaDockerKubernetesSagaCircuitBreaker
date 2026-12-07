package com.bank.frontoffice.common.error;

public class ConflictException extends BankException {

    public ConflictException(ErrorCode errorCode, String message) {
        super(errorCode, message);
    }

    public ConflictException(String message) {
        super(ErrorCode.DUPLICATE_RESOURCE, message);
    }
}
