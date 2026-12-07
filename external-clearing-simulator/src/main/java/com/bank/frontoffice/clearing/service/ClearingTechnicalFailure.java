package com.bank.frontoffice.clearing.service;

public class ClearingTechnicalFailure extends RuntimeException {

    private final int status;

    public ClearingTechnicalFailure(int status, String message) {
        super(message);
        this.status = status;
    }

    public int getStatus() {
        return status;
    }
}
