package com.bank.frontoffice.payment.client;

public record ClearingResponse(String clearingReference, String status, String reason) {
}
