package com.bank.frontoffice.account.messaging;

import com.bank.frontoffice.account.service.TransferSagaService;
import com.bank.frontoffice.common.enums.EventType;
import com.bank.frontoffice.common.events.PaymentCompletedEvent;
import com.bank.frontoffice.common.events.PaymentFailedEvent;
import com.bank.frontoffice.common.messaging.KafkaTopics;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

import java.nio.charset.StandardCharsets;

/**
 * Reacts to payment outcomes from payment-service. Unknown event types are ignored on
 * purpose so new events can be introduced without redeploying this consumer.
 */
@Component
public class AccountSagaListener {

    private static final Logger log = LoggerFactory.getLogger(AccountSagaListener.class);

    private final TransferSagaService transferSagaService;
    private final ObjectMapper objectMapper;

    public AccountSagaListener(TransferSagaService transferSagaService, ObjectMapper objectMapper) {
        this.transferSagaService = transferSagaService;
        this.objectMapper = objectMapper;
    }

    @KafkaListener(topics = KafkaTopics.SAGA_EVENTS, groupId = "${spring.kafka.consumer.group-id}")
    public void onSagaEvent(ConsumerRecord<String, String> record) {
        String eventTypeHeader = header(record, KafkaTopics.HEADER_EVENT_TYPE);
        if (eventTypeHeader == null) {
            log.warn("Ignoring record without eventType header at offset {}", record.offset());
            return;
        }
        String correlationId = header(record, KafkaTopics.HEADER_CORRELATION_ID);
        if (correlationId != null) {
            MDC.put("correlationId", correlationId);
        }
        try {
            EventType eventType = parse(eventTypeHeader);
            if (eventType == null) {
                log.debug("Ignoring unsupported event type {}", eventTypeHeader);
                return;
            }
            switch (eventType) {
                case PAYMENT_COMPLETED ->
                        transferSagaService.handlePaymentCompleted(
                                read(record.value(), PaymentCompletedEvent.class));
                case PAYMENT_FAILED ->
                        transferSagaService.handlePaymentFailed(
                                read(record.value(), PaymentFailedEvent.class));
                default -> log.debug("Account service does not handle {} events", eventType);
            }
        } finally {
            MDC.remove("correlationId");
        }
    }

    private EventType parse(String value) {
        try {
            return EventType.valueOf(value);
        } catch (IllegalArgumentException ex) {
            return null;
        }
    }

    private <T> T read(String payload, Class<T> type) {
        try {
            return objectMapper.readValue(payload, type);
        } catch (Exception ex) {
            // Malformed payload is not retryable; the error handler routes it to the DLT.
            throw new IllegalArgumentException("Malformed SAGA payload for " + type.getSimpleName(), ex);
        }
    }

    private static String header(ConsumerRecord<String, String> record, String name) {
        var header = record.headers().lastHeader(name);
        return header == null ? null : new String(header.value(), StandardCharsets.UTF_8);
    }
}
