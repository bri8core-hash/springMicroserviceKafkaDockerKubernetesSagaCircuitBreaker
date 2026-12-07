package com.bank.frontoffice.common.error;

public class ResourceNotFoundException extends BankException {

    public ResourceNotFoundException(String resource, String identifier) {
        super(ErrorCode.RESOURCE_NOT_FOUND, resource + " not found: " + identifier);
    }

    public ResourceNotFoundException(String message) {
        super(ErrorCode.RESOURCE_NOT_FOUND, message);
    }
}
