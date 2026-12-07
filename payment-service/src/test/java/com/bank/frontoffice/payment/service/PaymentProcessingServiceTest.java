package com.bank.frontoffice.payment.service;

import com.bank.frontoffice.common.enums.PaymentStatus;
import com.bank.frontoffice.common.events.FundsDebitedEvent;
import com.bank.frontoffice.payment.client.ClearingRejectedException;
import com.bank.frontoffice.payment.client.ClearingResponse;
import com.bank.frontoffice.payment.client.ClearingUnavailableException;
import com.bank.frontoffice.payment.domain.Payment;
import com.bank.frontoffice.payment.repository.PaymentRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.data.domain.PageRequest;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class PaymentProcessingServiceTest {

    @Mock
    private PaymentRepository paymentRepository;
    @Mock
    private PaymentStateService paymentStateService;
    @Mock
    private ClearingGateway clearingGateway;

    private PaymentProcessingService service;
    private Payment payment;

    @BeforeEach
    void setUp() {
        service = new PaymentProcessingService(paymentRepository, paymentStateService, clearingGateway, 20);
        FundsDebitedEvent event = new FundsDebitedEvent(
                UUID.randomUUID(), UUID.randomUUID(), "1000000001", "1000000002",
                "BANK001", "Diya Nair", new BigDecimal("200.00"), "INR", "TRF1", Instant.now());
        payment = new Payment(event);
    }

    @Test
    void successfulClearingMarksSuccess() {
        payment.beginAttempt();
        when(paymentStateService.claim(payment.getId())).thenReturn(Optional.of(payment));
        when(clearingGateway.submit(payment)).thenReturn(new ClearingResponse("CLR-1", "ACCEPTED", null));

        boolean processed = service.processPayment(payment.getId());

        assertThat(processed).isTrue();
        verify(paymentStateService).markSuccess(payment.getId(), "CLR-1");
    }

    @Test
    void businessRejectionMarksPermanentFailure() {
        payment.beginAttempt();
        when(paymentStateService.claim(payment.getId())).thenReturn(Optional.of(payment));
        when(clearingGateway.submit(payment)).thenThrow(new ClearingRejectedException("account closed"));

        service.processPayment(payment.getId());

        verify(paymentStateService).markPermanentFailure(eq(payment.getId()), eq("account closed"));
        verify(paymentStateService, never()).handleTransientFailure(any(), any());
    }

    @Test
    void transientFailureSchedulesRetry() {
        payment.beginAttempt();
        when(paymentStateService.claim(payment.getId())).thenReturn(Optional.of(payment));
        when(clearingGateway.submit(payment))
                .thenThrow(new ClearingUnavailableException("clearing down"));

        service.processPayment(payment.getId());

        verify(paymentStateService).handleTransientFailure(payment.getId(), "clearing down");
        verify(paymentStateService, never()).markSuccess(any(), any());
    }

    @Test
    void paymentAlreadyClaimedIsSkipped() {
        when(paymentStateService.claim(payment.getId())).thenReturn(Optional.empty());

        assertThat(service.processPayment(payment.getId())).isFalse();
        verify(clearingGateway, never()).submit(any());
    }

    @Test
    void batchRecoversStuckPaymentsAndProcessesDueOnes() {
        List<Payment> due = List.of(payment);
        when(paymentRepository.findDue(any(Instant.class), any(PageRequest.class))).thenReturn(due);
        when(paymentStateService.claim(payment.getId())).thenReturn(Optional.empty());

        int processed = service.processDuePayments();

        assertThat(processed).isZero();
        verify(paymentStateService).recoverStuckPayments();
    }
}
