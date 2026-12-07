package com.bank.frontoffice.payment.domain;

import com.bank.frontoffice.common.enums.PaymentStatus;
import com.bank.frontoffice.common.events.FundsDebitedEvent;
import com.bank.frontoffice.common.error.BankException;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class PaymentTest {

    private Payment newPayment() {
        FundsDebitedEvent event = new FundsDebitedEvent(
                UUID.randomUUID(), UUID.randomUUID(), "1000000001", "1000000002",
                "BANK001", "Diya Nair", new BigDecimal("200.00"), "INR", "TRF1", Instant.now());
        return new Payment(event);
    }

    @Test
    void newPaymentStartsPendingAndDueNow() {
        Payment payment = newPayment();

        assertThat(payment.getStatus()).isEqualTo(PaymentStatus.PENDING);
        assertThat(payment.getAttempts()).isZero();
        assertThat(payment.getNextAttemptAt()).isNotNull();
        assertThat(payment.getTransferReference()).isEqualTo("TRF1");
    }

    @Test
    void beginAttemptMovesToProcessingAndCountsAttempt() {
        Payment payment = newPayment();

        payment.beginAttempt();

        assertThat(payment.getStatus()).isEqualTo(PaymentStatus.PROCESSING);
        assertThat(payment.getAttempts()).isEqualTo(1);
        assertThat(payment.getNextAttemptAt()).isNull();
    }

    @Test
    void beginAttemptRejectedWhenNotPending() {
        Payment payment = newPayment();
        payment.beginAttempt();

        assertThatThrownBy(payment::beginAttempt).isInstanceOf(BankException.class);
    }

    @Test
    void markSuccessStoresClearingReference() {
        Payment payment = newPayment();
        payment.beginAttempt();

        payment.markSuccess("CLR-1");

        assertThat(payment.getStatus()).isEqualTo(PaymentStatus.SUCCESS);
        assertThat(payment.getExternalReference()).isEqualTo("CLR-1");
        assertThat(payment.getProcessedAt()).isNotNull();
    }

    @Test
    void scheduleRetryReturnsToPending() {
        Payment payment = newPayment();
        payment.beginAttempt();
        Instant next = Instant.now().plusSeconds(5);

        payment.scheduleRetry("timeout", next);

        assertThat(payment.getStatus()).isEqualTo(PaymentStatus.PENDING);
        assertThat(payment.getNextAttemptAt()).isEqualTo(next);
        assertThat(payment.getFailureReason()).isEqualTo("timeout");
    }

    @Test
    void failureReasonIsTruncatedToColumnLength() {
        Payment payment = newPayment();
        payment.beginAttempt();

        payment.markFailed("x".repeat(500));

        assertThat(payment.getFailureReason()).hasSize(255);
        assertThat(payment.getStatus()).isEqualTo(PaymentStatus.FAILED);
    }

    @Test
    void attemptsLeftHonoursMaximum() {
        Payment payment = newPayment();
        payment.beginAttempt();
        payment.scheduleRetry("retry", Instant.now());
        payment.beginAttempt();

        assertThat(payment.hasAttemptsLeft(3)).isTrue();
        payment.scheduleRetry("retry", Instant.now());
        payment.beginAttempt();

        assertThat(payment.hasAttemptsLeft(3)).isFalse();
    }

    @Test
    void recoverStuckAttemptResetsProcessingToPending() {
        Payment payment = newPayment();
        payment.beginAttempt();

        payment.recoverStuckAttempt();

        assertThat(payment.getStatus()).isEqualTo(PaymentStatus.PENDING);
        assertThat(payment.getNextAttemptAt()).isNotNull();
    }
}
