package com.bank.frontoffice.account.service;

import com.bank.frontoffice.account.domain.OutboxEvent;
import com.bank.frontoffice.account.repository.OutboxEventRepository;
import com.bank.frontoffice.common.events.SagaEvent;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;

import java.util.UUID;

/**
 * Writes SAGA messages into the transactional outbox. Must always be called from inside
 * the business transaction so the state change and the message commit together.
 */
@Service
public class OutboxService {

    private final OutboxEventRepository outboxRepository;
    private final ObjectMapper objectMapper;

    public OutboxService(OutboxEventRepository outboxRepository, ObjectMapper objectMapper) {
        this.outboxRepository = outboxRepository;
        this.objectMapper = objectMapper;
    }

    @Transactional
    public void append(UUID aggregateId, SagaEvent event) {
        if (!TransactionSynchronizationManager.isActualTransactionActive()) {
            throw new IllegalStateException("Outbox writes must participate in a business transaction");
        }
        String payload;
        try {
            payload = objectMapper.writeValueAsString(event);
        } catch (JsonProcessingException e) {
            throw new IllegalStateException("Unable to serialise outbox event " + event.eventType(), e);
        }
        outboxRepository.save(new OutboxEvent(aggregateId, event.eventType().name(), payload));
    }

    @Transactional
    public void markPublished(UUID outboxId) {
        outboxRepository.findById(outboxId).ifPresent(OutboxEvent::markPublished);
    }

    @Transactional
    public void markFailed(UUID outboxId, String error) {
        outboxRepository.findById(outboxId).ifPresent(event -> event.recordFailure(error));
    }
}
