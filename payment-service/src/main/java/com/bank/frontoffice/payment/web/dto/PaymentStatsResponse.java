package com.bank.frontoffice.payment.web.dto;

public record PaymentStatsResponse(long total, long pending, long processing, long success, long failed) {
}
