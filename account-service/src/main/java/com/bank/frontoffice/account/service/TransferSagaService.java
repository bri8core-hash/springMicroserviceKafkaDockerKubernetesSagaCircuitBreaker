package com.bank.frontoffice.account.service;

import com.bank.frontoffice.account.domain.AccountTransaction;
import com.bank.frontoffice.account.domain.BankAccount;
import com.bank.frontoffice.account.domain.ProcessedEvent;
import com.bank.frontoffice.account.domain.Transfer;
import com.bank.frontoffice.account.repository.AccountTransactionRepository;
import com.bank.frontoffice.account.repository.BankAccountRepository;
import com.bank.frontoffice.account.repository.ProcessedEventRepository;
import com.bank.frontoffice.account.repository.TransferRepository;
import com.bank.frontoffice.common.enums.TransactionType;
import com.bank.frontoffice.common.enums.TransferStatus;
import com.bank.frontoffice.common.events.PaymentCompletedEvent;
import com.bank.frontoffice.common.events.PaymentFailedEvent;
import com.bank.frontoffice.common.events.TransferStatusChangedEvent;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.util.UUID;

/**
 * Consumer side of the choreography. All methods are idempotent: the inbox table plus the
 * transfer state machine guarantee that a redelivered Kafka message never credits or
 * debits twice.
 */
@Service
public class TransferSagaService {

    private static final Logger log = LoggerFactory.getLogger(TransferSagaService.class);
    private static final String CONSUMER = "account-service";

    private final TransferRepository transferRepository;
    private final BankAccountRepository accountRepository;
    private final AccountTransactionRepository transactionRepository;
    private final ProcessedEventRepository processedEventRepository;
    private final OutboxService outboxService;
    private final String bankCode;

    public TransferSagaService(TransferRepository transferRepository,
                               BankAccountRepository accountRepository,
                               AccountTransactionRepository transactionRepository,
                               ProcessedEventRepository processedEventRepository,
                               OutboxService outboxService,
                               @Value("${bank.code:BANK001}") String bankCode) {
        this.transferRepository = transferRepository;
        this.accountRepository = accountRepository;
        this.transactionRepository = transactionRepository;
        this.processedEventRepository = processedEventRepository;
        this.outboxService = outboxService;
        this.bankCode = bankCode;
    }

    /**
     * Payment succeeded: credit the target account when it is held by this bank and mark
     * the transfer COMPLETED.
     */
    @Transactional
    public void handlePaymentCompleted(PaymentCompletedEvent event) {
        if (alreadyProcessed(event.eventId())) {
            return;
        }
        Transfer transfer = lockTransfer(event.transferId());

        if (amountMismatch(transfer, event.amount())) {
            throw new IllegalArgumentException("PaymentCompleted amount does not match transfer " + transfer.getReference());
        }
        if (transfer.getStatus() == TransferStatus.COMPLETED) {
            markProcessed(event.eventId());
            return;
        }
        if (transfer.getStatus() != TransferStatus.DEBITED) {
            log.warn("Ignoring PAYMENT_COMPLETED for transfer {} in state {}", transfer.getReference(), transfer.getStatus());
            markProcessed(event.eventId());
            return;
        }

        if (isInternal(transfer)) {
            BankAccount target = accountRepository.findByAccountNumberForUpdate(transfer.getTargetAccountNumber())
                    .orElseThrow(() -> new IllegalStateException(
                            "Internal target account disappeared: " + transfer.getTargetAccountNumber()));
            target.credit(transfer.getAmount());
            transactionRepository.save(new AccountTransaction(
                    target.getId(),
                    target.getAccountNumber(),
                    TransactionType.TRANSFER_CREDIT,
                    transfer.getAmount(),
                    target.getBalance(),
                    transfer.getReference(),
                    "Incoming transfer from " + transfer.getSourceAccountNumber(),
                    transfer.getId()));
        }

        transfer.markCompleted(event.paymentId(), event.externalReference());
        outboxService.append(transfer.getId(), new TransferStatusChangedEvent(
                UUID.randomUUID(), transfer.getId(), transfer.getReference(), TransferStatus.COMPLETED,
                null, Instant.now()));
        markProcessed(event.eventId());
        log.info("Transfer {} completed (payment {})", transfer.getReference(), event.paymentId());
    }

    /**
     * Payment failed permanently: compensating transaction re-credits the source account
     * and moves the transfer to COMPENSATED.
     */
    @Transactional
    public void handlePaymentFailed(PaymentFailedEvent event) {
        if (alreadyProcessed(event.eventId())) {
            return;
        }
        Transfer transfer = lockTransfer(event.transferId());

        if (transfer.getStatus() == TransferStatus.COMPENSATED || transfer.getStatus() == TransferStatus.FAILED) {
            markProcessed(event.eventId());
            return;
        }
        if (transfer.getStatus() != TransferStatus.DEBITED) {
            log.warn("Ignoring PAYMENT_FAILED for transfer {} in state {} (reason: {})",
                    transfer.getReference(), transfer.getStatus(), event.reason());
            markProcessed(event.eventId());
            return;
        }

        transfer.markCompensating(event.reason());
        BankAccount source = accountRepository.findByAccountNumberForUpdate(transfer.getSourceAccountNumber())
                .orElseThrow(() -> new IllegalStateException(
                        "Source account disappeared during compensation: " + transfer.getSourceAccountNumber()));
        source.credit(transfer.getAmount());
        transactionRepository.save(new AccountTransaction(
                source.getId(),
                source.getAccountNumber(),
                TransactionType.REVERSAL_CREDIT,
                transfer.getAmount(),
                source.getBalance(),
                "REV-" + transfer.getReference(),
                "Reversal of failed transfer " + transfer.getReference() + ": " + event.reason(),
                transfer.getId()));

        transfer.markCompensated();
        outboxService.append(transfer.getId(), new TransferStatusChangedEvent(
                UUID.randomUUID(), transfer.getId(), transfer.getReference(), TransferStatus.COMPENSATED,
                event.reason(), Instant.now()));
        markProcessed(event.eventId());
        log.warn("Transfer {} compensated after payment failure: {}", transfer.getReference(), event.reason());
    }

    private boolean alreadyProcessed(UUID eventId) {
        if (processedEventRepository.existsById(eventId)) {
            log.info("Skipping already processed event {}", eventId);
            return true;
        }
        return false;
    }

    private void markProcessed(UUID eventId) {
        processedEventRepository.save(new ProcessedEvent(eventId, CONSUMER));
    }

    private Transfer lockTransfer(UUID transferId) {
        return transferRepository.findByIdForUpdate(transferId)
                .orElseThrow(() -> new IllegalArgumentException("Unknown transfer in SAGA event: " + transferId));
    }

    private boolean isInternal(Transfer transfer) {
        return bankCode.equalsIgnoreCase(transfer.getTargetBankCode());
    }

    private static boolean amountMismatch(Transfer transfer, java.math.BigDecimal amount) {
        return amount == null || transfer.getAmount().compareTo(amount) != 0;
    }
}
