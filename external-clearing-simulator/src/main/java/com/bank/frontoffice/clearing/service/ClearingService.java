package com.bank.frontoffice.clearing.service;

import com.bank.frontoffice.clearing.web.ClearingPaymentRequest;
import com.bank.frontoffice.clearing.web.ClearingPaymentResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ThreadLocalRandom;

/**
 * Deterministic clearing simulator with a controllable failure rate.
 *
 * <p>Deterministic hooks (useful in demos and tests):</p>
 * <ul>
 *   <li>amount scale 4 (e.g. 10.1234) &rarr; HTTP 422 business rejection</li>
 *   <li>target account ending 0000 &rarr; HTTP 422 business rejection</li>
 *   <li>beneficiary containing "TIMEOUT" &rarr; HTTP 504 after the configured delay</li>
 *   <li>otherwise &rarr; success, or HTTP 503 with probability {@code clearing.failure-rate}</li>
 * </ul>
 *
 * <p>Requests are idempotent by {@code Idempotency-Key}: a retry returns the original
 * decision, exactly like a real clearing house.</p>
 */
@Service
public class ClearingService {

    private static final Logger log = LoggerFactory.getLogger(ClearingService.class);

    private final Map<String, Decision> decisions = new ConcurrentHashMap<>();
    private volatile double failureRate;
    private final long timeoutDelayMs;

    public ClearingService(@Value("${clearing.failure-rate:0.0}") double failureRate,
                           @Value("${clearing.timeout-delay-ms:1500}") long timeoutDelayMs) {
        this.failureRate = clamp(failureRate);
        this.timeoutDelayMs = timeoutDelayMs;
    }

    public ClearingPaymentResponse submit(String idempotencyKey, ClearingPaymentRequest request) {
        Decision decision = decisions.computeIfAbsent(idempotencyKey, key -> decide(request));
        log.info("Clearing decision for key={} reference={}: {}", idempotencyKey,
                request.paymentReference(), decision.outcome());

        switch (decision.outcome()) {
            case REJECTED -> throw new ClearingBusinessRejection(decision.reason());
            case TIMEOUT -> {
                sleep(timeoutDelayMs);
                throw new ClearingTechnicalFailure(504, "Clearing house timed out");
            }
            case UNAVAILABLE -> throw new ClearingTechnicalFailure(503, "Clearing house unavailable");
            case ACCEPTED -> {
                return new ClearingPaymentResponse(decision.reference(), "ACCEPTED", null);
            }
            default -> throw new IllegalStateException("Unknown outcome " + decision.outcome());
        }
    }

    public void setFailureRate(double rate) {
        this.failureRate = clamp(rate);
        log.info("Clearing failure rate set to {}", this.failureRate);
    }

    public double getFailureRate() {
        return failureRate;
    }

    public void reset() {
        decisions.clear();
        log.info("Clearing simulator state reset");
    }

    public int decisionCount() {
        return decisions.size();
    }

    private Decision decide(ClearingPaymentRequest request) {
        if (request.amount().scale() > 2) {
            return new Decision(Outcome.REJECTED, null, "Amount must have at most 2 decimal places");
        }
        if (request.targetAccountNumber().endsWith("0000")) {
            return new Decision(Outcome.REJECTED, null, "Beneficiary account is closed");
        }
        if (request.beneficiaryName().toUpperCase().contains("TIMEOUT")) {
            return new Decision(Outcome.TIMEOUT, null, "Simulated timeout");
        }
        if (ThreadLocalRandom.current().nextDouble() < failureRate) {
            return new Decision(Outcome.UNAVAILABLE, null, "Simulated transient failure");
        }
        String reference = "CLR-" + UUID.randomUUID().toString().substring(0, 12).toUpperCase();
        return new Decision(Outcome.ACCEPTED, reference, null);
    }

    private static void sleep(long millis) {
        try {
            Thread.sleep(millis);
        } catch (InterruptedException ex) {
            Thread.currentThread().interrupt();
        }
    }

    private static double clamp(double rate) {
        return Math.max(0.0, Math.min(1.0, rate));
    }

    private enum Outcome { ACCEPTED, REJECTED, TIMEOUT, UNAVAILABLE }

    private record Decision(Outcome outcome, String reference, String reason) {
    }
}
