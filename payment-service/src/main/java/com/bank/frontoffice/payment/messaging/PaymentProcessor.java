package com.bank.frontoffice.payment.messaging;

import com.bank.frontoffice.payment.service.PaymentProcessingService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

/**
 * Polls due payments. Polling (instead of a blocking listener) keeps Kafka consumption
 * fast, survives restarts and pairs naturally with the outbox/inbox pattern.
 */
@Component
@ConditionalOnProperty(name = "bank.payments.processor-enabled", havingValue = "true", matchIfMissing = true)
public class PaymentProcessor {

    private static final Logger log = LoggerFactory.getLogger(PaymentProcessor.class);

    private final PaymentProcessingService paymentProcessingService;

    public PaymentProcessor(PaymentProcessingService paymentProcessingService) {
        this.paymentProcessingService = paymentProcessingService;
    }

    @Scheduled(fixedDelayString = "${bank.payments.poll-interval-ms:2000}",
            initialDelayString = "${bank.payments.initial-delay-ms:4000}")
    public void poll() {
        try {
            int processed = paymentProcessingService.processDuePayments();
            if (processed > 0) {
                log.info("Processed {} due payment(s)", processed);
            }
        } catch (Exception ex) {
            log.error("Payment processor poll failed", ex);
        }
    }
}
