package com.bank.frontoffice.account.service;

import com.bank.frontoffice.account.domain.OutboxEvent;
import com.bank.frontoffice.account.repository.OutboxEventRepository;
import com.bank.frontoffice.common.messaging.KafkaTopics;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.TimeUnit;

/**
 * Relays committed outbox rows to Kafka. The send is intentionally synchronous per row
 * (simple, ordered, testable); throughput can be improved later by batching or by a CDC
 * connector such as Debezium without changing the producer side.
 */
@Component
@ConditionalOnProperty(name = "bank.outbox.publisher-enabled", havingValue = "true", matchIfMissing = true)
public class OutboxPublisher {

    private static final Logger log = LoggerFactory.getLogger(OutboxPublisher.class);

    private final OutboxEventRepository outboxRepository;
    private final OutboxService outboxService;
    private final KafkaTemplate<String, String> kafkaTemplate;
    private final Duration sendTimeout;

    public OutboxPublisher(OutboxEventRepository outboxRepository,
                           OutboxService outboxService,
                           KafkaTemplate<String, String> kafkaTemplate,
                           @Value("${bank.outbox.send-timeout-ms:5000}") long sendTimeoutMs) {
        this.outboxRepository = outboxRepository;
        this.outboxService = outboxService;
        this.kafkaTemplate = kafkaTemplate;
        this.sendTimeout = Duration.ofMillis(sendTimeoutMs);
    }

    @Scheduled(fixedDelayString = "${bank.outbox.poll-interval-ms:2000}",
            initialDelayString = "${bank.outbox.initial-delay-ms:3000}")
    public void publishPending() {
        List<OutboxEvent> pending = outboxRepository.findTop50ByPublishedAtIsNullOrderByCreatedAtAsc();
        for (OutboxEvent event : pending) {
            publish(event);
        }
    }

    /** Package visible so integration tests can trigger a single reliable publish. */
    public void publish(OutboxEvent event) {
        var record = new org.apache.kafka.clients.producer.ProducerRecord<String, String>(
                KafkaTopics.SAGA_EVENTS,
                null,
                event.getAggregateId().toString(),
                event.getPayload());
        record.headers().add(KafkaTopics.HEADER_EVENT_TYPE, event.getEventType().getBytes(StandardCharsets.UTF_8));
        record.headers().add(KafkaTopics.HEADER_EVENT_ID, event.getId().toString().getBytes(StandardCharsets.UTF_8));
        record.headers().add(KafkaTopics.HEADER_CORRELATION_ID, UUID.randomUUID().toString().getBytes(StandardCharsets.UTF_8));

        try {
            kafkaTemplate.send(record).get(sendTimeout.toMillis(), TimeUnit.MILLISECONDS);
            outboxService.markPublished(event.getId());
            log.debug("Published outbox event {} ({})", event.getId(), event.getEventType());
        } catch (Exception ex) {
            log.warn("Unable to publish outbox event {}: {}", event.getId(), ex.toString());
            outboxService.markFailed(event.getId(), ex.toString());
        }
    }
}
