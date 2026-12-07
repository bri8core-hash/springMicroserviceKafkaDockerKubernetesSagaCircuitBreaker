package com.bank.frontoffice.account.service;

import com.bank.frontoffice.account.domain.AccountTransaction;
import com.bank.frontoffice.account.domain.BankAccount;
import com.bank.frontoffice.account.domain.Transfer;
import com.bank.frontoffice.account.repository.AccountTransactionRepository;
import com.bank.frontoffice.account.repository.BankAccountRepository;
import com.bank.frontoffice.account.repository.TransferRepository;
import com.bank.frontoffice.account.web.dto.CreateTransferRequest;
import com.bank.frontoffice.account.web.dto.TransferResponse;
import com.bank.frontoffice.common.api.PageResponse;
import com.bank.frontoffice.common.enums.TransactionType;
import com.bank.frontoffice.common.enums.TransferStatus;
import com.bank.frontoffice.common.error.BankException;
import com.bank.frontoffice.common.error.ConflictException;
import com.bank.frontoffice.common.error.ErrorCode;
import com.bank.frontoffice.common.error.ResourceNotFoundException;
import com.bank.frontoffice.common.events.FundsDebitedEvent;
import jakarta.persistence.criteria.Predicate;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.security.SecureRandom;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * Starts the transfer SAGA: validates and debits the source account, records the ledger
 * entry and stores a FUNDS_DEBITED event in the outbox, all in one local transaction.
 */
@Service
public class TransferService {

    private static final SecureRandom RANDOM = new SecureRandom();

    private final TransferRepository transferRepository;
    private final BankAccountRepository accountRepository;
    private final AccountTransactionRepository transactionRepository;
    private final OutboxService outboxService;
    private final String bankCode;

    public TransferService(TransferRepository transferRepository,
                           BankAccountRepository accountRepository,
                           AccountTransactionRepository transactionRepository,
                           OutboxService outboxService,
                           @Value("${bank.code:BANK001}") String bankCode) {
        this.transferRepository = transferRepository;
        this.accountRepository = accountRepository;
        this.transactionRepository = transactionRepository;
        this.outboxService = outboxService;
        this.bankCode = bankCode;
    }

    @Transactional
    public TransferResponse initiate(CreateTransferRequest request, String idempotencyKey) {
        String key = normalize(idempotencyKey);
        if (key != null) {
            Transfer existing = transferRepository.findByIdempotencyKey(key).orElse(null);
            if (existing != null) {
                return TransferResponse.from(existing);
            }
        }

        if (request.sourceAccountNumber().equals(request.targetAccountNumber())
                && bankCode.equalsIgnoreCase(request.targetBankCode())) {
            throw new ConflictException(ErrorCode.INVALID_TRANSFER_STATE,
                    "Source and target accounts must be different");
        }

        BankAccount source = accountRepository.findByAccountNumberForUpdate(request.sourceAccountNumber())
                .orElseThrow(() -> new ResourceNotFoundException("Account", request.sourceAccountNumber()));

        source.ensureActive();
        source.ensureCurrency(request.currency());
        source.ensureWithinTransferLimit(request.amount());

        boolean internal = bankCode.equalsIgnoreCase(request.targetBankCode());
        if (internal) {
            BankAccount target = accountRepository.findByAccountNumber(request.targetAccountNumber())
                    .orElseThrow(() -> new ResourceNotFoundException("Account", request.targetAccountNumber()));
            target.ensureActive();
            target.ensureCurrency(request.currency());
        }

        String reference = nextReference();
        source.debit(request.amount());

        Transfer transfer = new Transfer(
                reference,
                source.getId(),
                source.getAccountNumber(),
                request.targetAccountNumber(),
                request.targetBankCode().toUpperCase(),
                request.beneficiaryName().trim(),
                BankAccount.money(request.amount()),
                request.currency().toUpperCase(),
                request.description(),
                key);

        transferRepository.save(transfer);

        transactionRepository.save(new AccountTransaction(
                source.getId(),
                source.getAccountNumber(),
                TransactionType.TRANSFER_DEBIT,
                BankAccount.money(request.amount()),
                source.getBalance(),
                reference,
                request.description() == null ? "Transfer to " + request.beneficiaryName() : request.description(),
                transfer.getId()));

        transfer.markDebited();

        outboxService.append(transfer.getId(), new FundsDebitedEvent(
                UUID.randomUUID(),
                transfer.getId(),
                source.getAccountNumber(),
                transfer.getTargetAccountNumber(),
                transfer.getTargetBankCode(),
                transfer.getBeneficiaryName(),
                transfer.getAmount(),
                transfer.getCurrency(),
                transfer.getReference(),
                Instant.now()));

        return TransferResponse.from(transfer);
    }

    @Transactional(readOnly = true)
    public TransferResponse get(UUID transferId) {
        return TransferResponse.from(requireTransfer(transferId));
    }

    @Transactional(readOnly = true)
    public Transfer requireTransfer(UUID transferId) {
        return transferRepository.findById(transferId)
                .orElseThrow(() -> new ResourceNotFoundException("Transfer", transferId.toString()));
    }

    @Transactional(readOnly = true)
    public PageResponse<TransferResponse> search(TransferStatus status, String accountNumber, int page, int size) {
        Pageable pageable = PageRequest.of(Math.max(0, page), Math.min(Math.max(size, 1), 100),
                Sort.by(Sort.Direction.DESC, "createdAt"));
        Specification<Transfer> specification = (root, query, cb) -> {
            List<Predicate> predicates = new ArrayList<>();
            if (status != null) {
                predicates.add(cb.equal(root.get("status"), status));
            }
            if (accountNumber != null && !accountNumber.isBlank()) {
                String number = accountNumber.trim();
                predicates.add(cb.or(
                        cb.equal(root.get("sourceAccountNumber"), number),
                        cb.equal(root.get("targetAccountNumber"), number)));
            }
            return cb.and(predicates.toArray(Predicate[]::new));
        };
        Page<Transfer> result = transferRepository.findAll(specification, pageable);
        return PageResponse.of(result.map(TransferResponse::from).getContent(), result.getNumber(),
                result.getSize(), result.getTotalElements());
    }

    private String nextReference() {
        for (int attempt = 0; attempt < 20; attempt++) {
            String candidate = "TRF" + System.currentTimeMillis() % 100_000_000
                    + (char) ('A' + RANDOM.nextInt(26))
                    + (char) ('A' + RANDOM.nextInt(26));
            if (transferRepository.findByReference(candidate).isEmpty()) {
                return candidate;
            }
        }
        throw new BankException(ErrorCode.INTERNAL_ERROR, "Unable to allocate a transfer reference");
    }

    private static String normalize(String idempotencyKey) {
        return idempotencyKey == null || idempotencyKey.isBlank() ? null : idempotencyKey.trim();
    }
}
