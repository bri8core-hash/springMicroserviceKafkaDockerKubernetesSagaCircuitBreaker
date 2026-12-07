package com.bank.frontoffice.payment.service;

import com.bank.frontoffice.payment.domain.OutboxEvent;
import com.bank.frontoffice.payment.repository.OutboxEventRepository;
import com.bank.frontoffice.common.events.SagaEvent;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.util.UUID;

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
        try {
            outboxRepository.save(new OutboxEvent(
                    aggregateId, event.eventType().name(), objectMapper.writeValueAsString(event)));
        } catch (JsonProcessingException e) {
            throw new IllegalStateException("Unable to serialise outbox event " + event.eventType(), e);
        }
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
