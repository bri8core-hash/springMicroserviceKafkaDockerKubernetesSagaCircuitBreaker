package com.bank.frontoffice.account.service;

import com.bank.frontoffice.account.domain.AccountTransaction;
import com.bank.frontoffice.account.domain.BankAccount;
import com.bank.frontoffice.account.domain.Customer;
import com.bank.frontoffice.account.domain.CustomerStatus;
import com.bank.frontoffice.account.repository.AccountTransactionRepository;
import com.bank.frontoffice.account.repository.BankAccountRepository;
import com.bank.frontoffice.account.repository.CustomerRepository;
import com.bank.frontoffice.account.web.dto.AccountResponse;
import com.bank.frontoffice.account.web.dto.MoneyMovementRequest;
import com.bank.frontoffice.account.web.dto.OpenAccountRequest;
import com.bank.frontoffice.account.web.dto.TransactionResponse;
import com.bank.frontoffice.common.api.PageResponse;
import com.bank.frontoffice.common.enums.AccountStatus;
import com.bank.frontoffice.common.enums.AccountType;
import com.bank.frontoffice.common.enums.TransactionType;
import com.bank.frontoffice.common.error.BankException;
import com.bank.frontoffice.common.error.ErrorCode;
import com.bank.frontoffice.common.error.ResourceNotFoundException;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.security.SecureRandom;
import java.util.UUID;

@Service
public class AccountService {

    private static final SecureRandom RANDOM = new SecureRandom();
    private static final BigDecimal DEFAULT_LIMIT = new BigDecimal("500000.00");

    private final BankAccountRepository accountRepository;
    private final AccountTransactionRepository transactionRepository;
    private final CustomerRepository customerRepository;
    private final String defaultCurrency;

    public AccountService(BankAccountRepository accountRepository,
                          AccountTransactionRepository transactionRepository,
                          CustomerRepository customerRepository,
                          @Value("${bank.currency.default:INR}") String defaultCurrency) {
        this.accountRepository = accountRepository;
        this.transactionRepository = transactionRepository;
        this.customerRepository = customerRepository;
        this.defaultCurrency = defaultCurrency;
    }

    @Transactional
    public AccountResponse openAccount(OpenAccountRequest request) {
        Customer customer = customerRepository.findById(request.customerId())
                .orElseThrow(() -> new ResourceNotFoundException("Customer", request.customerId().toString()));
        if (customer.getStatus() != CustomerStatus.ACTIVE) {
            throw new BankException(ErrorCode.ACCOUNT_NOT_ACTIVE,
                    "Customer %s is %s".formatted(customer.getCustomerNumber(), customer.getStatus()));
        }

        String currency = request.currency() == null || request.currency().isBlank()
                ? defaultCurrency
                : request.currency().toUpperCase();
        BigDecimal limit = request.dailyTransferLimit() == null ? DEFAULT_LIMIT : request.dailyTransferLimit();

        BankAccount account = new BankAccount(
                nextAccountNumber(),
                customer.getId(),
                request.accountType(),
                currency,
                request.openingDeposit(),
                limit);
        accountRepository.save(account);

        if (request.openingDeposit().signum() > 0) {
            transactionRepository.save(new AccountTransaction(
                    account.getId(),
                    account.getAccountNumber(),
                    TransactionType.DEPOSIT,
                    BankAccount.money(request.openingDeposit()),
                    account.getBalance(),
                    reference("OPEN"),
                    "Opening deposit",
                    null));
        }
        return AccountResponse.from(account, customer.getFullName());
    }

    @Transactional
    public AccountResponse deposit(String accountNumber, MoneyMovementRequest request) {
        BankAccount account = lockAccount(accountNumber);
        account.credit(request.amount());
        transactionRepository.save(new AccountTransaction(
                account.getId(),
                account.getAccountNumber(),
                TransactionType.DEPOSIT,
                BankAccount.money(request.amount()),
                account.getBalance(),
                reference("DEP"),
                description(request.description(), "Cash deposit"),
                null));
        return toResponse(account);
    }

    @Transactional
    public AccountResponse withdraw(String accountNumber, MoneyMovementRequest request) {
        BankAccount account = lockAccount(accountNumber);
        account.debit(request.amount());
        transactionRepository.save(new AccountTransaction(
                account.getId(),
                account.getAccountNumber(),
                TransactionType.WITHDRAWAL,
                BankAccount.money(request.amount()),
                account.getBalance(),
                reference("WDR"),
                description(request.description(), "Cash withdrawal"),
                null));
        return toResponse(account);
    }

    @Transactional(readOnly = true)
    public AccountResponse get(String accountNumber) {
        return toResponse(accountRepository.findByAccountNumber(accountNumber)
                .orElseThrow(() -> new ResourceNotFoundException("Account", accountNumber)));
    }

    @Transactional(readOnly = true)
    public PageResponse<AccountResponse> list(UUID customerId, int page, int size) {
        Pageable pageable = PageRequest.of(Math.max(0, page), Math.min(Math.max(size, 1), 100));
        Page<BankAccount> result = customerId == null
                ? accountRepository.findAll(pageable)
                : accountRepository.findByCustomerId(customerId, pageable);
        return PageResponse.of(result.map(this::toResponse).getContent(), result.getNumber(),
                result.getSize(), result.getTotalElements());
    }

    @Transactional(readOnly = true)
    public PageResponse<TransactionResponse> transactions(String accountNumber, int page, int size) {
        if (!accountRepository.existsByAccountNumber(accountNumber)) {
            throw new ResourceNotFoundException("Account", accountNumber);
        }
        Pageable pageable = PageRequest.of(Math.max(0, page), Math.min(Math.max(size, 1), 100));
        Page<AccountTransaction> result =
                transactionRepository.findByAccountNumberOrderByCreatedAtDesc(accountNumber, pageable);
        return PageResponse.of(result.map(TransactionResponse::from).getContent(), result.getNumber(),
                result.getSize(), result.getTotalElements());
    }

    @Transactional
    public AccountResponse changeStatus(String accountNumber, AccountStatus status) {
        BankAccount account = lockAccount(accountNumber);
        switch (status) {
            case ACTIVE -> account.activate();
            case FROZEN -> account.freeze();
            case CLOSED -> account.close();
        }
        return toResponse(account);
    }

    private BankAccount lockAccount(String accountNumber) {
        return accountRepository.findByAccountNumberForUpdate(accountNumber)
                .orElseThrow(() -> new ResourceNotFoundException("Account", accountNumber));
    }

    private AccountResponse toResponse(BankAccount account) {
        String customerName = customerRepository.findById(account.getCustomerId())
                .map(Customer::getFullName)
                .orElse("Unknown customer");
        return AccountResponse.from(account, customerName);
    }

    private String nextAccountNumber() {
        for (int attempt = 0; attempt < 20; attempt++) {
            String candidate = "100" + (10_000_000 + RANDOM.nextInt(90_000_000));
            if (!accountRepository.existsByAccountNumber(candidate)) {
                return candidate;
            }
        }
        throw new IllegalStateException("Unable to allocate a unique account number");
    }

    private static String reference(String prefix) {
        return prefix + "-" + UUID.randomUUID().toString().substring(0, 8).toUpperCase();
    }

    private static String description(String provided, String fallback) {
        return provided == null || provided.isBlank() ? fallback : provided.trim();
    }
}
