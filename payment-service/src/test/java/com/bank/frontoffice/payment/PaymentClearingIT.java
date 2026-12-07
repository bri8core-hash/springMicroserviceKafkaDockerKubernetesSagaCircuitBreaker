package com.bank.frontoffice.payment;

import com.bank.frontoffice.common.enums.PaymentStatus;
import com.bank.frontoffice.common.events.FundsDebitedEvent;
import com.bank.frontoffice.payment.client.ClearingUnavailableException;
import com.bank.frontoffice.payment.domain.Payment;
import com.bank.frontoffice.payment.repository.OutboxEventRepository;
import com.bank.frontoffice.payment.repository.PaymentRepository;
import com.bank.frontoffice.payment.repository.ProcessedEventRepository;
import com.bank.frontoffice.payment.service.ClearingGateway;
import com.bank.frontoffice.payment.service.PaymentCommandService;
import com.bank.frontoffice.payment.service.PaymentProcessingService;
import com.github.tomakehurst.wiremock.WireMockServer;
import io.github.resilience4j.circuitbreaker.CircuitBreaker;
import io.github.resilience4j.circuitbreaker.CircuitBreakerRegistry;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

import java.math.BigDecimal;
import java.time.Instant;
import java.util.UUID;

import static com.github.tomakehurst.wiremock.client.WireMock.aResponse;
import static com.github.tomakehurst.wiremock.client.WireMock.post;
import static com.github.tomakehurst.wiremock.client.WireMock.postRequestedFor;
import static com.github.tomakehurst.wiremock.client.WireMock.urlEqualTo;
import static com.github.tomakehurst.wiremock.core.WireMockConfiguration.options;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

/**
 * Exercises the payment-service SAGA participant against a mocked external clearing
 * house (WireMock), with a real H2 database and the real Resilience4j policy. No Kafka
 * broker and no Docker are needed.
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@ActiveProfiles("test")
class PaymentClearingIT {

    private static final WireMockServer WIREMOCK = new WireMockServer(options().dynamicPort());

    static {
        WIREMOCK.start();
    }

    @DynamicPropertySource
    static void clearingProperties(DynamicPropertyRegistry registry) {
        registry.add("clients.clearing.url", () -> "http://localhost:" + WIREMOCK.port());
    }

    @AfterAll
    static void stopWireMock() {
        WIREMOCK.stop();
    }

    @Autowired
    private PaymentCommandService paymentCommandService;
    @Autowired
    private PaymentProcessingService paymentProcessingService;
    @Autowired
    private PaymentRepository paymentRepository;
    @Autowired
    private OutboxEventRepository outboxEventRepository;
    @Autowired
    private ProcessedEventRepository processedEventRepository;
    @Autowired
    private ClearingGateway clearingGateway;
    @Autowired
    private CircuitBreakerRegistry circuitBreakerRegistry;

    @BeforeEach
    void resetState() {
        WIREMOCK.resetAll();
        outboxEventRepository.deleteAll();
        paymentRepository.deleteAll();
        processedEventRepository.deleteAll();
        circuitBreakerRegistry.circuitBreaker("clearingService").reset();
    }

    private FundsDebitedEvent debitedEvent(String amount) {
        return new FundsDebitedEvent(
                UUID.randomUUID(), UUID.randomUUID(), "1000000001", "1000000002",
                "BANK001", "Diya Nair", new BigDecimal(amount), "INR", "TRF-IT", Instant.now());
    }

    private Payment accept(FundsDebitedEvent event) {
        paymentCommandService.accept(event);
        return paymentRepository.findByTransferId(event.transferId()).orElseThrow();
    }

    @Test
    void fundsDebitedCreatesPendingPaymentIdempotently() {
        FundsDebitedEvent event = debitedEvent("150.00");
        Payment first = accept(event);
        assertThat(first.getStatus()).isEqualTo(PaymentStatus.PENDING);

        // redelivery must not create a second payment
        paymentCommandService.accept(event);

        assertThat(paymentRepository.count()).isEqualTo(1);
    }

    @Test
    void acceptedClearingMarksPaymentSuccessfulAndEmitsCompletedEvent() {
        WIREMOCK.stubFor(post(urlEqualTo("/api/v1/clearing/payments"))
                .willReturn(aResponse()
                        .withStatus(200)
                        .withHeader("Content-Type", "application/json")
                        .withBody("{\"clearingReference\":\"CLR-IT-1\",\"status\":\"ACCEPTED\"}")));

        Payment payment = accept(debitedEvent("200.00"));

        assertThat(paymentProcessingService.processPayment(payment.getId())).isTrue();

        Payment reloaded = paymentRepository.findById(payment.getId()).orElseThrow();
        assertThat(reloaded.getStatus()).isEqualTo(PaymentStatus.SUCCESS);
        assertThat(reloaded.getExternalReference()).isEqualTo("CLR-IT-1");
        assertThat(outboxEventRepository.findAll())
                .anyMatch(event -> event.getEventType().equals("PAYMENT_COMPLETED"));

        WIREMOCK.verify(postRequestedFor(urlEqualTo("/api/v1/clearing/payments"))
                .withHeader("Idempotency-Key", com.github.tomakehurst.wiremock.client.WireMock.equalTo(payment.getId().toString())));
    }

    @Test
    void businessRejectionFailsPaymentImmediatelyAndEmitsFailedEvent() {
        WIREMOCK.stubFor(post(urlEqualTo("/api/v1/clearing/payments"))
                .willReturn(aResponse()
                        .withStatus(422)
                        .withHeader("Content-Type", "application/json")
                        .withBody("{\"code\":\"REJECTED\",\"message\":\"beneficiary account is closed\"}")));

        Payment payment = accept(debitedEvent("75.00"));

        paymentProcessingService.processPayment(payment.getId());

        Payment reloaded = paymentRepository.findById(payment.getId()).orElseThrow();
        assertThat(reloaded.getStatus()).isEqualTo(PaymentStatus.FAILED);
        assertThat(reloaded.getFailureReason()).contains("422");
        assertThat(outboxEventRepository.findAll())
                .anyMatch(event -> event.getEventType().equals("PAYMENT_FAILED"));
    }

    @Test
    void transientClearingFailureSchedulesRetry() {
        WIREMOCK.stubFor(post(urlEqualTo("/api/v1/clearing/payments"))
                .willReturn(aResponse().withStatus(503)));

        Payment payment = accept(debitedEvent("80.00"));

        paymentProcessingService.processPayment(payment.getId());

        Payment reloaded = paymentRepository.findById(payment.getId()).orElseThrow();
        assertThat(reloaded.getStatus()).isEqualTo(PaymentStatus.PENDING);
        assertThat(reloaded.getAttempts()).isPositive();
        assertThat(reloaded.getNextAttemptAt()).isNotNull();
        assertThat(outboxEventRepository.findAll())
                .noneMatch(event -> event.getEventType().equals("PAYMENT_FAILED"));
    }

    @Test
    void circuitBreakerOpensAfterRepeatedClearingFailuresAndFailsFast() {
        WIREMOCK.stubFor(post(urlEqualTo("/api/v1/clearing/payments"))
                .willReturn(aResponse().withStatus(503)));

        Payment payment = accept(debitedEvent("90.00"));

        CircuitBreaker breaker = circuitBreakerRegistry.circuitBreaker("clearingService");
        for (int attempt = 0; attempt < 12 && breaker.getState() != CircuitBreaker.State.OPEN; attempt++) {
            try {
                clearingGateway.submit(payment);
            } catch (ClearingUnavailableException expected) {
                // retry/fallback translated the HTTP failure
            }
        }

        assertThat(breaker.getState()).isEqualTo(CircuitBreaker.State.OPEN);
        assertThatThrownBy(() -> clearingGateway.submit(payment))
                .isInstanceOf(ClearingUnavailableException.class);
    }
}
