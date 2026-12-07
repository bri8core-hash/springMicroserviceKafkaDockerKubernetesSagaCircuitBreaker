package com.bank.frontoffice.payment.service;

import com.bank.frontoffice.payment.domain.OutboxEvent;
import com.bank.frontoffice.payment.repository.OutboxEventRepository;
import com.bank.frontoffice.common.messaging.KafkaTopics;
import org.apache.kafka.clients.producer.ProducerRecord;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.TimeUnit;

@Component
@ConditionalOnProperty(name = "bank.outbox.publisher-enabled", havingValue = "true", matchIfMissing = true)
public class OutboxPublisher {

    private static final Logger log = LoggerFactory.getLogger(OutboxPublisher.class);

    private final OutboxEventRepository outboxRepository;
    private final OutboxService outboxService;
    private final KafkaTemplate<String, String> kafkaTemplate;
    private final long sendTimeoutMs;

    public OutboxPublisher(OutboxEventRepository outboxRepository,
                           OutboxService outboxService,
                           KafkaTemplate<String, String> kafkaTemplate,
                           @Value("${bank.outbox.send-timeout-ms:5000}") long sendTimeoutMs) {
        this.outboxRepository = outboxRepository;
        this.outboxService = outboxService;
        this.kafkaTemplate = kafkaTemplate;
        this.sendTimeoutMs = sendTimeoutMs;
    }

    @Scheduled(fixedDelayString = "${bank.outbox.poll-interval-ms:2000}",
            initialDelayString = "${bank.outbox.initial-delay-ms:3000}")
    public void publishPending() {
        List<OutboxEvent> pending = outboxRepository.findTop50ByPublishedAtIsNullOrderByCreatedAtAsc();
        for (OutboxEvent event : pending) {
            publish(event);
        }
    }

    public void publish(OutboxEvent event) {
        ProducerRecord<String, String> record = new ProducerRecord<>(
                KafkaTopics.SAGA_EVENTS,
                null,
                event.getAggregateId().toString(),
                event.getPayload());
        record.headers().add(KafkaTopics.HEADER_EVENT_TYPE, event.getEventType().getBytes(StandardCharsets.UTF_8));
        record.headers().add(KafkaTopics.HEADER_EVENT_ID, event.getId().toString().getBytes(StandardCharsets.UTF_8));
        record.headers().add(KafkaTopics.HEADER_CORRELATION_ID, UUID.randomUUID().toString().getBytes(StandardCharsets.UTF_8));
        try {
            kafkaTemplate.send(record).get(sendTimeoutMs, TimeUnit.MILLISECONDS);
            outboxService.markPublished(event.getId());
        } catch (Exception ex) {
            log.warn("Unable to publish outbox event {}: {}", event.getId(), ex.toString());
            outboxService.markFailed(event.getId(), ex.toString());
        }
    }
}
