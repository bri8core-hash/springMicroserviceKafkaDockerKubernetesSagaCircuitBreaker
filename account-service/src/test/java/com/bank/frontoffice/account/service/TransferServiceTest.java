package com.bank.frontoffice.account.service;

import com.bank.frontoffice.account.domain.BankAccount;
import com.bank.frontoffice.account.domain.Transfer;
import com.bank.frontoffice.account.repository.AccountTransactionRepository;
import com.bank.frontoffice.account.repository.BankAccountRepository;
import com.bank.frontoffice.account.repository.TransferRepository;
import com.bank.frontoffice.account.web.dto.CreateTransferRequest;
import com.bank.frontoffice.account.web.dto.TransferResponse;
import com.bank.frontoffice.common.enums.AccountType;
import com.bank.frontoffice.common.enums.TransferStatus;
import com.bank.frontoffice.common.error.InsufficientFundsException;
import com.bank.frontoffice.common.events.FundsDebitedEvent;
import com.bank.frontoffice.common.events.SagaEvent;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.math.BigDecimal;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.lenient;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class TransferServiceTest {

    @Mock
    private TransferRepository transferRepository;
    @Mock
    private BankAccountRepository accountRepository;
    @Mock
    private AccountTransactionRepository transactionRepository;
    @Mock
    private OutboxService outboxService;

    private TransferService service;
    private BankAccount source;

    @BeforeEach
    void setUp() {
        service = new TransferService(transferRepository, accountRepository, transactionRepository,
                outboxService, "BANK001");
        source = new BankAccount("1000000001", UUID.randomUUID(), AccountType.SAVINGS, "INR",
                new BigDecimal("1000.00"), new BigDecimal("5000.00"));
        lenient().when(transferRepository.save(any(Transfer.class))).thenAnswer(invocation -> invocation.getArgument(0));
        lenient().when(transferRepository.findByReference(anyString())).thenReturn(Optional.empty());
    }

    private CreateTransferRequest request(String target, String bank, String amount) {
        return new CreateTransferRequest("1000000001", target, bank, "Diya Nair",
                new BigDecimal(amount), "INR", "monthly rent");
    }

    @Test
    void internalTransferDebitsSourceAndAppendsFundsDebitedEvent() {
        BankAccount target = new BankAccount("1000000002", UUID.randomUUID(), AccountType.SAVINGS, "INR",
                new BigDecimal("50.00"), new BigDecimal("5000.00"));
        when(accountRepository.findByAccountNumberForUpdate("1000000001")).thenReturn(Optional.of(source));
        when(accountRepository.findByAccountNumber("1000000002")).thenReturn(Optional.of(target));

        TransferResponse response = service.initiate(request("1000000002", "BANK001", "200.00"), "key-1");

        assertThat(response.status()).isEqualTo(TransferStatus.DEBITED);
        assertThat(source.getBalance()).isEqualByComparingTo("800.00");
        assertThat(target.getBalance()).isEqualByComparingTo("50.00");

        ArgumentCaptor<SagaEvent> event = ArgumentCaptor.forClass(SagaEvent.class);
        verify(outboxService).append(any(UUID.class), event.capture());
        assertThat(event.getValue()).isInstanceOf(FundsDebitedEvent.class);
        FundsDebitedEvent debited = (FundsDebitedEvent) event.getValue();
        assertThat(debited.amount()).isEqualByComparingTo("200.00");
        assertThat(debited.sourceAccountNumber()).isEqualTo("1000000001");
    }

    @Test
    void externalTransferDoesNotCreditAnyAccountYet() {
        when(accountRepository.findByAccountNumberForUpdate("1000000001")).thenReturn(Optional.of(source));

        TransferResponse response = service.initiate(request("5550001111", "BANK999", "100.00"), null);

        assertThat(response.status()).isEqualTo(TransferStatus.DEBITED);
        assertThat(source.getBalance()).isEqualByComparingTo("900.00");
        verify(accountRepository, never()).findByAccountNumber(anyString());
    }

    @Test
    void idempotencyKeyReturnsExistingTransferWithoutDebitingAgain() {
        Transfer existing = new Transfer("TRF-EXISTING", source.getId(), "1000000001", "1000000002",
                "BANK001", "Diya Nair", new BigDecimal("200.00"), "INR", null, "key-1");
        existing.markDebited();
        when(transferRepository.findByIdempotencyKey("key-1")).thenReturn(Optional.of(existing));

        TransferResponse response = service.initiate(request("1000000002", "BANK001", "200.00"), "key-1");

        assertThat(response.reference()).isEqualTo("TRF-EXISTING");
        assertThat(source.getBalance()).isEqualByComparingTo("1000.00");
        verify(outboxService, never()).append(any(), any());
    }

    @Test
    void insufficientFundsDoesNotCreateTransferOrEvent() {
        when(accountRepository.findByAccountNumberForUpdate("1000000001")).thenReturn(Optional.of(source));

        assertThatThrownBy(() -> service.initiate(request("5550001111", "BANK999", "1200.00"), null))
                .isInstanceOf(InsufficientFundsException.class);

        verify(transferRepository, never()).save(any());
        verify(outboxService, never()).append(any(), any());
        assertThat(source.getBalance()).isEqualByComparingTo("1000.00");
    }
}
