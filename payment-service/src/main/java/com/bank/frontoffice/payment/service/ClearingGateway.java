package com.bank.frontoffice.payment.service;

import com.bank.frontoffice.payment.client.ClearingClient;
import com.bank.frontoffice.payment.client.ClearingRejectedException;
import com.bank.frontoffice.payment.client.ClearingRequest;
import com.bank.frontoffice.payment.client.ClearingResponse;
import com.bank.frontoffice.payment.client.ClearingUnavailableException;
import com.bank.frontoffice.payment.domain.Payment;
import io.github.resilience4j.circuitbreaker.annotation.CircuitBreaker;
import io.github.resilience4j.retry.annotation.Retry;
import org.springframework.stereotype.Service;

/**
 * Resilience boundary around the clearing house call.
 *
 * <p>Retry handles short blips (2 attempts, 300 ms apart); the circuit breaker stops
 * hammering a dead dependency and fails fast once 50% of the last 10 calls failed. Both
 * are configured in application.yml, not in code.</p>
 */
@Service
public class ClearingGateway {

    private final ClearingClient clearingClient;

    public ClearingGateway(ClearingClient clearingClient) {
        this.clearingClient = clearingClient;
    }

    @CircuitBreaker(name = "clearingService", fallbackMethod = "circuitOpen")
    @Retry(name = "clearingService")
    public ClearingResponse submit(Payment payment) {
        ClearingRequest request = new ClearingRequest(
                payment.getTransferReference(),
                payment.getSourceAccountNumber(),
                payment.getTargetAccountNumber(),
                payment.getTargetBankCode(),
                payment.getBeneficiaryName(),
                payment.getAmount(),
                payment.getCurrency());
        return clearingClient.submitPayment(request, payment.getId().toString());
    }

    /**
     * Business rejections must not be translated into transient failures: doing so would
     * retry a deterministic 4xx and ultimately compensate instead of failing immediately.
     * Resilience4j picks the most specific fallback, so this overload wins over the
     * generic one below.
     */
    @SuppressWarnings("unused")
    private ClearingResponse circuitOpen(Payment payment, ClearingRejectedException rejected) {
        throw rejected;
    }

    @SuppressWarnings("unused")
    private ClearingResponse circuitOpen(Payment payment, Throwable error) {
        if (error instanceof ClearingUnavailableException unavailable) {
            throw unavailable;
        }
        throw new ClearingUnavailableException(
                "Clearing circuit is open or call failed: " + error.getMessage(), error);
    }
}
