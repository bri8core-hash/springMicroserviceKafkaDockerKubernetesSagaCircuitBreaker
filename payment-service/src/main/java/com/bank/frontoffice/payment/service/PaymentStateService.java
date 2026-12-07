package com.bank.frontoffice.payment.service;

import com.bank.frontoffice.common.enums.PaymentStatus;
import com.bank.frontoffice.common.events.PaymentCompletedEvent;
import com.bank.frontoffice.common.events.PaymentFailedEvent;
import com.bank.frontoffice.payment.domain.Payment;
import com.bank.frontoffice.payment.repository.PaymentRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

/**
 * Owns every short database transaction of the payment lifecycle. The external clearing
 * call deliberately happens outside these transactions; the PROCESSING state plus
 * nextAttemptAt column make the workflow crash-safe and retryable.
 */
@Service
public class PaymentStateService {

    private static final Logger log = LoggerFactory.getLogger(PaymentStateService.class);

    private final PaymentRepository paymentRepository;
    private final OutboxService outboxService;
    private final int maxAttempts;
    private final long retryBackoffSeconds;
    private final long stuckTimeoutMinutes;

    public PaymentStateService(PaymentRepository paymentRepository,
                               OutboxService outboxService,
                               @Value("${bank.payments.max-attempts:3}") int maxAttempts,
                               @Value("${bank.payments.retry-backoff-seconds:2}") long retryBackoffSeconds,
                               @Value("${bank.payments.stuck-timeout-minutes:5}") long stuckTimeoutMinutes) {
        this.paymentRepository = paymentRepository;
        this.outboxService = outboxService;
        this.maxAttempts = maxAttempts;
        this.retryBackoffSeconds = retryBackoffSeconds;
        this.stuckTimeoutMinutes = stuckTimeoutMinutes;
    }

    /**
     * Locks the row, verifies it is still due and moves it to PROCESSING. Returning empty
     * means another worker already claimed it or it is not due yet.
     */
    @Transactional
    public Optional<Payment> claim(UUID paymentId) {
        Payment payment = paymentRepository.findByIdForUpdate(paymentId).orElse(null);
        if (payment == null || payment.getStatus() != PaymentStatus.PENDING) {
            return Optional.empty();
        }
        if (payment.getNextAttemptAt() != null && payment.getNextAttemptAt().isAfter(Instant.now())) {
            return Optional.empty();
        }
        payment.beginAttempt();
        return Optional.of(payment);
    }

    @Transactional
    public void markSuccess(UUID paymentId, String clearingReference) {
        Payment payment = lock(paymentId);
        if (payment.getStatus() != PaymentStatus.PROCESSING) {
            log.warn("Ignoring success for payment {} in state {}", paymentId, payment.getStatus());
            return;
        }
        payment.markSuccess(clearingReference);
        outboxService.append(payment.getId(), new PaymentCompletedEvent(
                UUID.randomUUID(),
                payment.getTransferId(),
                payment.getId(),
                clearingReference,
                payment.getAmount(),
                payment.getCurrency(),
                Instant.now()));
        log.info("Payment {} for transfer {} cleared as {}", paymentId, payment.getTransferId(), clearingReference);
    }

    /** Clearing rejected the instruction (4xx): no retry, compensate immediately. */
    @Transactional
    public void markPermanentFailure(UUID paymentId, String reason) {
        Payment payment = lock(paymentId);
        if (payment.getStatus() != PaymentStatus.PROCESSING) {
            return;
        }
        payment.markFailed(reason);
        publishFailure(payment, reason);
        log.warn("Payment {} rejected permanently: {}", paymentId, reason);
    }

    /** Technical failure (5xx/timeout/open circuit): retry with exponential backoff. */
    @Transactional
    public void handleTransientFailure(UUID paymentId, String reason) {
        Payment payment = lock(paymentId);
        if (payment.getStatus() != PaymentStatus.PROCESSING) {
            return;
        }
        if (payment.hasAttemptsLeft(maxAttempts)) {
            long delaySeconds = retryBackoffSeconds <= 0
                    ? 0
                    : retryBackoffSeconds * (1L << Math.min(payment.getAttempts() - 1, 5));
            payment.scheduleRetry(reason, Instant.now().plusSeconds(delaySeconds));
            log.warn("Payment {} failed transiently (attempt {}), retrying in {}s: {}",
                    paymentId, payment.getAttempts(), delaySeconds, reason);
        } else {
            String message = "Clearing failed after %d attempts: %s".formatted(payment.getAttempts(), reason);
            payment.markFailed(message);
            publishFailure(payment, message);
            log.error("Payment {} exhausted retries: {}", paymentId, message);
        }
    }

    /**
     * Recovers rows stuck in PROCESSING because the instance crashed mid-call. Safe
     * because the clearing house deduplicates on the Idempotency-Key.
     */
    @Transactional
    public int recoverStuckPayments() {
        Instant cutoff = Instant.now().minusSeconds(stuckTimeoutMinutes * 60);
        List<Payment> stuck = paymentRepository.findStuck(cutoff);
        for (Payment payment : stuck) {
            payment.recoverStuckAttempt();
            log.warn("Recovered stuck payment {} (attempt {})", payment.getId(), payment.getAttempts());
        }
        return stuck.size();
    }

    private void publishFailure(Payment payment, String reason) {
        outboxService.append(payment.getId(), new PaymentFailedEvent(
                UUID.randomUUID(),
                payment.getTransferId(),
                payment.getId(),
                payment.getAmount(),
                payment.getCurrency(),
                reason,
                false,
                Instant.now()));
    }

    private Payment lock(UUID paymentId) {
        return paymentRepository.findByIdForUpdate(paymentId)
                .orElseThrow(() -> new IllegalStateException("Payment disappeared: " + paymentId));
    }
}
