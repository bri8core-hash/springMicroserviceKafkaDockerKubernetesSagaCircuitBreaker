package com.bank.frontoffice.payment.messaging;

import com.bank.frontoffice.common.enums.EventType;
import com.bank.frontoffice.common.events.FundsDebitedEvent;
import com.bank.frontoffice.common.messaging.KafkaTopics;
import com.bank.frontoffice.payment.service.PaymentCommandService;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.slf4j.MDC;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.stereotype.Component;

import java.nio.charset.StandardCharsets;

@Component
public class FundsDebitedListener {

    private static final Logger log = LoggerFactory.getLogger(FundsDebitedListener.class);

    private final PaymentCommandService paymentCommandService;
    private final ObjectMapper objectMapper;

    public FundsDebitedListener(PaymentCommandService paymentCommandService, ObjectMapper objectMapper) {
        this.paymentCommandService = paymentCommandService;
        this.objectMapper = objectMapper;
    }

    @KafkaListener(topics = KafkaTopics.SAGA_EVENTS, groupId = "${spring.kafka.consumer.group-id}")
    public void onSagaEvent(ConsumerRecord<String, String> record) {
        String eventType = header(record, KafkaTopics.HEADER_EVENT_TYPE);
        if (!EventType.FUNDS_DEBITED.name().equals(eventType)) {
            log.debug("payment-service ignores event type {}", eventType);
            return;
        }
        String correlationId = header(record, KafkaTopics.HEADER_CORRELATION_ID);
        if (correlationId != null) {
            MDC.put("correlationId", correlationId);
        }
        try {
            FundsDebitedEvent event = objectMapper.readValue(record.value(), FundsDebitedEvent.class);
            paymentCommandService.accept(event);
        } catch (com.fasterxml.jackson.core.JsonProcessingException ex) {
            // Not retryable - routed to bank.saga.events.dlt by the error handler.
            throw new IllegalArgumentException("Malformed FUNDS_DEBITED payload at offset " + record.offset(), ex);
        } finally {
            MDC.remove("correlationId");
        }
    }

    private static String header(ConsumerRecord<String, String> record, String name) {
        var header = record.headers().lastHeader(name);
        return header == null ? null : new String(header.value(), StandardCharsets.UTF_8);
    }
}
