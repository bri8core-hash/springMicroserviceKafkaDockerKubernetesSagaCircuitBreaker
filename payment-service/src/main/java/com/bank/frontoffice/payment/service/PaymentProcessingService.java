package com.bank.frontoffice.payment.service;

import com.bank.frontoffice.payment.client.ClearingRejectedException;
import com.bank.frontoffice.payment.client.ClearingResponse;
import com.bank.frontoffice.payment.domain.Payment;
import com.bank.frontoffice.payment.repository.PaymentRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.domain.PageRequest;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

/**
 * Drives the asynchronous payment step: claim a due payment, call the clearing house
 * outside any transaction, then record the outcome (and the outbox event) atomically.
 */
@Service
public class PaymentProcessingService {

    private static final Logger log = LoggerFactory.getLogger(PaymentProcessingService.class);

    private final PaymentRepository paymentRepository;
    private final PaymentStateService paymentStateService;
    private final ClearingGateway clearingGateway;
    private final int batchSize;

    public PaymentProcessingService(PaymentRepository paymentRepository,
                                    PaymentStateService paymentStateService,
                                    ClearingGateway clearingGateway,
                                    @Value("${bank.payments.batch-size:20}") int batchSize) {
        this.paymentRepository = paymentRepository;
        this.paymentStateService = paymentStateService;
        this.clearingGateway = clearingGateway;
        this.batchSize = batchSize;
    }

    /**
     * @return number of payments that were claimed and processed in this poll
     */
    public int processDuePayments() {
        paymentStateService.recoverStuckPayments();
        List<UUID> due = paymentRepository.findDue(Instant.now(), PageRequest.of(0, batchSize))
                .stream()
                .map(Payment::getId)
                .toList();

        int processed = 0;
        for (UUID paymentId : due) {
            try {
                if (processPayment(paymentId)) {
                    processed++;
                }
            } catch (Exception ex) {
                // A failure of one payment must never stop the batch.
                log.error("Unexpected error while processing payment {}", paymentId, ex);
            }
        }
        return processed;
    }

    public boolean processPayment(UUID paymentId) {
        Optional<Payment> claimed = paymentStateService.claim(paymentId);
        if (claimed.isEmpty()) {
            return false;
        }
        Payment payment = claimed.get();
        try {
            ClearingResponse response = clearingGateway.submit(payment);
            paymentStateService.markSuccess(payment.getId(), response.clearingReference());
        } catch (ClearingRejectedException rejected) {
            paymentStateService.markPermanentFailure(payment.getId(), rejected.getMessage());
        } catch (Exception transientFailure) {
            paymentStateService.handleTransientFailure(payment.getId(), rootMessage(transientFailure));
        }
        return true;
    }

    private static String rootMessage(Throwable throwable) {
        Throwable cursor = throwable;
        while (cursor.getCause() != null) {
            cursor = cursor.getCause();
        }
        String message = cursor.getMessage();
        return message == null ? cursor.getClass().getSimpleName() : message;
    }
}
