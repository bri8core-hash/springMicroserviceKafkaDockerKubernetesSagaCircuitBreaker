package com.bank.frontoffice.clearing.service;

public class ClearingBusinessRejection extends RuntimeException {

    public ClearingBusinessRejection(String message) {
        super(message);
    }
}
