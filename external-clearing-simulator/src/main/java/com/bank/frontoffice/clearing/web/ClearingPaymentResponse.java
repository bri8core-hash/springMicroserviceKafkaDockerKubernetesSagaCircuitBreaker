package com.bank.frontoffice.clearing.web;

public record ClearingPaymentResponse(String clearingReference, String status, String reason) {
}
