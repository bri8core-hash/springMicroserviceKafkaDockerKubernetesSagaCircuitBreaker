package com.bank.frontoffice.payment.service;

import com.bank.frontoffice.common.events.FundsDebitedEvent;
import com.bank.frontoffice.payment.domain.Payment;
import com.bank.frontoffice.payment.domain.ProcessedEvent;
import com.bank.frontoffice.payment.repository.PaymentRepository;
import com.bank.frontoffice.payment.repository.ProcessedEventRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

/**
 * Consumes FUNDS_DEBITED and materialises a PENDING payment. The unique transfer_id and
 * the inbox table make duplicate deliveries harmless.
 */
@Service
public class PaymentCommandService {

    private static final Logger log = LoggerFactory.getLogger(PaymentCommandService.class);
    private static final String CONSUMER = "payment-service";

    private final PaymentRepository paymentRepository;
    private final ProcessedEventRepository processedEventRepository;

    public PaymentCommandService(PaymentRepository paymentRepository,
                                 ProcessedEventRepository processedEventRepository) {
        this.paymentRepository = paymentRepository;
        this.processedEventRepository = processedEventRepository;
    }

    @Transactional
    public boolean accept(FundsDebitedEvent event) {
        if (processedEventRepository.existsById(event.eventId())) {
            log.info("Ignoring duplicate FUNDS_DEBITED {}", event.eventId());
            return false;
        }
        if (!paymentRepository.existsByTransferId(event.transferId())) {
            Payment payment = paymentRepository.save(new Payment(event));
            log.info("Accepted transfer {} as payment {}", event.transferReference(), payment.getId());
        } else {
            log.info("Payment already exists for transfer {}, skipping creation", event.transferId());
        }
        processedEventRepository.save(new ProcessedEvent(event.eventId(), CONSUMER));
        return true;
    }
}
