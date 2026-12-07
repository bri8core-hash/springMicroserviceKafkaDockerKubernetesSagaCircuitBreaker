package com.bank.frontoffice.account.service;

import com.bank.frontoffice.account.domain.BankAccount;
import com.bank.frontoffice.account.domain.Transfer;
import com.bank.frontoffice.account.repository.AccountTransactionRepository;
import com.bank.frontoffice.account.repository.BankAccountRepository;
import com.bank.frontoffice.account.repository.ProcessedEventRepository;
import com.bank.frontoffice.account.repository.TransferRepository;
import com.bank.frontoffice.common.enums.AccountType;
import com.bank.frontoffice.common.enums.TransferStatus;
import com.bank.frontoffice.common.events.PaymentCompletedEvent;
import com.bank.frontoffice.common.events.PaymentFailedEvent;
import com.bank.frontoffice.common.events.SagaEvent;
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
import static org.mockito.Mockito.lenient;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class TransferSagaServiceTest {

    @Mock
    private TransferRepository transferRepository;
    @Mock
    private BankAccountRepository accountRepository;
    @Mock
    private AccountTransactionRepository transactionRepository;
    @Mock
    private ProcessedEventRepository processedEventRepository;
    @Mock
    private OutboxService outboxService;

    private TransferSagaService service;
    private Transfer transfer;
    private BankAccount source;
    private BankAccount target;

    @BeforeEach
    void setUp() {
        service = new TransferSagaService(transferRepository, accountRepository, transactionRepository,
                processedEventRepository, outboxService, "BANK001");

        source = new BankAccount("1000000001", UUID.randomUUID(), AccountType.SAVINGS, "INR",
                new BigDecimal("800.00"), new BigDecimal("5000.00"));
        target = new BankAccount("1000000002", UUID.randomUUID(), AccountType.SAVINGS, "INR",
                new BigDecimal("50.00"), new BigDecimal("5000.00"));
        transfer = new Transfer("TRF1", source.getId(), source.getAccountNumber(), target.getAccountNumber(),
                "BANK001", "Diya Nair", new BigDecimal("200.00"), "INR", null, null);
        transfer.markDebited();

        lenient().when(processedEventRepository.existsById(any())).thenReturn(false);
        lenient().when(transferRepository.findByIdForUpdate(transfer.getId())).thenReturn(Optional.of(transfer));
    }

    @Test
    void paymentCompletedCreditsInternalTargetAndCompletesTransfer() {
        when(accountRepository.findByAccountNumberForUpdate("1000000002")).thenReturn(Optional.of(target));

        service.handlePaymentCompleted(new PaymentCompletedEvent(
                UUID.randomUUID(), transfer.getId(), UUID.randomUUID(), "CLR-1",
                new BigDecimal("200.00"), "INR", Instant.now()));

        assertThat(target.getBalance()).isEqualByComparingTo("250.00");
        assertThat(transfer.getStatus()).isEqualTo(TransferStatus.COMPLETED);
        verify(transactionRepository).save(any());
        verify(processedEventRepository).save(any());

        ArgumentCaptor<SagaEvent> event = ArgumentCaptor.forClass(SagaEvent.class);
        verify(outboxService).append(any(), event.capture());
        assertThat(event.getValue().eventType().name()).isEqualTo("TRANSFER_COMPLETED");
    }

    @Test
    void paymentCompletedForExternalTransferDoesNotCreditAnyAccount() {
        Transfer external = new Transfer("TRF2", source.getId(), "1000000001", "9990001111",
                "BANK999", "External", new BigDecimal("200.00"), "INR", null, null);
        external.markDebited();
        when(transferRepository.findByIdForUpdate(external.getId())).thenReturn(Optional.of(external));

        service.handlePaymentCompleted(new PaymentCompletedEvent(
                UUID.randomUUID(), external.getId(), UUID.randomUUID(), "CLR-2",
                new BigDecimal("200.00"), "INR", Instant.now()));

        assertThat(external.getStatus()).isEqualTo(TransferStatus.COMPLETED);
        verify(accountRepository, never()).findByAccountNumberForUpdate(any());
    }

    @Test
    void paymentFailedCompensatesSourceAccount() {
        when(accountRepository.findByAccountNumberForUpdate("1000000001")).thenReturn(Optional.of(source));

        service.handlePaymentFailed(new PaymentFailedEvent(
                UUID.randomUUID(), transfer.getId(), UUID.randomUUID(),
                new BigDecimal("200.00"), "INR", "clearing rejected", false, Instant.now()));

        assertThat(source.getBalance()).isEqualByComparingTo("1000.00");
        assertThat(transfer.getStatus()).isEqualTo(TransferStatus.COMPENSATED);
        verify(transactionRepository).save(any());
        verify(processedEventRepository).save(any());
    }

    @Test
    void duplicateEventIsIgnored() {
        lenient().when(processedEventRepository.existsById(any())).thenReturn(true);

        service.handlePaymentFailed(new PaymentFailedEvent(
                UUID.randomUUID(), transfer.getId(), UUID.randomUUID(),
                new BigDecimal("200.00"), "INR", "duplicate", false, Instant.now()));

        assertThat(source.getBalance()).isEqualByComparingTo("800.00");
        assertThat(transfer.getStatus()).isEqualTo(TransferStatus.DEBITED);
        verify(outboxService, never()).append(any(), any());
    }

    @Test
    void paymentCompletedWithWrongAmountIsRejected() {
        org.assertj.core.api.Assertions.assertThatThrownBy(() -> service.handlePaymentCompleted(
                        new PaymentCompletedEvent(UUID.randomUUID(), transfer.getId(), UUID.randomUUID(),
                                "CLR-1", new BigDecimal("999.00"), "INR", Instant.now())))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessageContaining("amount");
        assertThat(transfer.getStatus()).isEqualTo(TransferStatus.DEBITED);
    }
}
