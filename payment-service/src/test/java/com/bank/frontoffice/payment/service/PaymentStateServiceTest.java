package com.bank.frontoffice.payment.service;

import com.bank.frontoffice.common.enums.PaymentStatus;
import com.bank.frontoffice.common.events.FundsDebitedEvent;
import com.bank.frontoffice.common.events.SagaEvent;
import com.bank.frontoffice.payment.domain.Payment;
import com.bank.frontoffice.payment.repository.PaymentRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class PaymentStateServiceTest {

    @Mock
    private PaymentRepository paymentRepository;
    @Mock
    private OutboxService outboxService;

    private PaymentStateService service;
    private Payment payment;

    @BeforeEach
    void setUp() {
        service = new PaymentStateService(paymentRepository, outboxService, 2, 0, 5);
        FundsDebitedEvent event = new FundsDebitedEvent(
                UUID.randomUUID(), UUID.randomUUID(), "1000000001", "1000000002",
                "BANK001", "Diya Nair", new BigDecimal("200.00"), "INR", "TRF1", Instant.now());
        payment = new Payment(event);
        when(paymentRepository.findByIdForUpdate(payment.getId())).thenReturn(Optional.of(payment));
    }

    @Test
    void claimMovesDuePaymentToProcessing() {
        Optional<Payment> claimed = service.claim(payment.getId());

        assertThat(claimed).isPresent();
        assertThat(payment.getStatus()).isEqualTo(PaymentStatus.PROCESSING);
    }

    @Test
    void claimSkipsPaymentAlreadyProcessing() {
        payment.beginAttempt();

        assertThat(service.claim(payment.getId())).isEmpty();
    }

    @Test
    void claimSkipsPaymentWhoseRetryIsInTheFuture() {
        payment.scheduleRetry("timeout", Instant.now().plusSeconds(60));

        assertThat(service.claim(payment.getId())).isEmpty();
        assertThat(payment.getStatus()).isEqualTo(PaymentStatus.PENDING);
    }

    @Test
    void successMarksPaymentAndAppendsCompletedEvent() {
        payment.beginAttempt();

        service.markSuccess(payment.getId(), "CLR-1");

        assertThat(payment.getStatus()).isEqualTo(PaymentStatus.SUCCESS);
        ArgumentCaptor<SagaEvent> event = ArgumentCaptor.forClass(SagaEvent.class);
        verify(outboxService).append(any(), event.capture());
        assertThat(event.getValue().eventType().name()).isEqualTo("PAYMENT_COMPLETED");
    }

    @Test
    void transientFailureRetriesWhileAttemptsRemain() {
        payment.beginAttempt();

        service.handleTransientFailure(payment.getId(), "timeout");

        assertThat(payment.getStatus()).isEqualTo(PaymentStatus.PENDING);
        assertThat(payment.getNextAttemptAt()).isNotNull();
        verify(outboxService, never()).append(any(), any());
    }

    @Test
    void transientFailurePublishesPermanentFailureWhenAttemptsExhausted() {
        payment.beginAttempt();
        payment.scheduleRetry("first", Instant.now());
        payment.beginAttempt();

        service.handleTransientFailure(payment.getId(), "still down");

        assertThat(payment.getStatus()).isEqualTo(PaymentStatus.FAILED);
        ArgumentCaptor<SagaEvent> event = ArgumentCaptor.forClass(SagaEvent.class);
        verify(outboxService).append(any(), event.capture());
        assertThat(event.getValue().eventType().name()).isEqualTo("PAYMENT_FAILED");
    }

    @Test
    void permanentFailurePublishesEventImmediately() {
        payment.beginAttempt();

        service.markPermanentFailure(payment.getId(), "account closed");

        assertThat(payment.getStatus()).isEqualTo(PaymentStatus.FAILED);
        verify(outboxService).append(any(), any());
    }
}
