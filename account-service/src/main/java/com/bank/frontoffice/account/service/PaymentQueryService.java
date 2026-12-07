package com.bank.frontoffice.account.service;

import com.bank.frontoffice.account.client.PaymentQueryResult;
import com.bank.frontoffice.account.client.PaymentServiceClient;
import feign.FeignException;
import io.github.resilience4j.circuitbreaker.annotation.CircuitBreaker;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

import java.util.UUID;

/**
 * Synchronous, best effort view of the payment state used by the transfer detail screen.
 * The SAGA never depends on this call - it is read-only sugar for the UI and is protected
 * by a circuit breaker with a graceful fallback.
 */
@Service
public class PaymentQueryService {

    private static final Logger log = LoggerFactory.getLogger(PaymentQueryService.class);

    private final PaymentServiceClient paymentServiceClient;

    public PaymentQueryService(PaymentServiceClient paymentServiceClient) {
        this.paymentServiceClient = paymentServiceClient;
    }

    @CircuitBreaker(name = "paymentQuery", fallbackMethod = "fallback")
    public PaymentQueryResult lookup(UUID transferId) {
        try {
            return PaymentQueryResult.ok(paymentServiceClient.getByTransfer(transferId));
        } catch (FeignException.NotFound notFound) {
            return PaymentQueryResult.notFound();
        }
    }

    @SuppressWarnings("unused")
    private PaymentQueryResult fallback(UUID transferId, Throwable error) {
        log.warn("payment-service lookup for transfer {} unavailable: {}", transferId, error.toString());
        return PaymentQueryResult.unavailable("Payment service is temporarily unavailable");
    }
}
