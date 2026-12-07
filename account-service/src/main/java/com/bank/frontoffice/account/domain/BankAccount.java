package com.bank.frontoffice.account.domain;

import com.bank.frontoffice.common.enums.AccountStatus;
import com.bank.frontoffice.common.enums.AccountType;
import com.bank.frontoffice.common.error.BankException;
import com.bank.frontoffice.common.error.ErrorCode;
import com.bank.frontoffice.common.error.InsufficientFundsException;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Index;
import jakarta.persistence.Table;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.UUID;

@Entity
@Table(name = "bank_account", indexes = {
        @Index(name = "ix_account_number", columnList = "account_number", unique = true),
        @Index(name = "ix_account_customer", columnList = "customer_id")
})
public class BankAccount extends BaseEntity {

    @Column(name = "account_number", nullable = false, length = 20, unique = true)
    private String accountNumber;

    @Column(name = "customer_id", nullable = false, length = 36)
    private UUID customerId;

    @Enumerated(EnumType.STRING)
    @Column(name = "account_type", nullable = false, length = 20)
    private AccountType type;

    @Enumerated(EnumType.STRING)
    @Column(name = "status", nullable = false, length = 20)
    private AccountStatus status = AccountStatus.ACTIVE;

    @Column(name = "currency", nullable = false, length = 3)
    private String currency;

    @Column(name = "balance", nullable = false, precision = 19, scale = 2)
    private BigDecimal balance = BigDecimal.ZERO.setScale(2, RoundingMode.HALF_EVEN);

    @Column(name = "daily_transfer_limit", nullable = false, precision = 19, scale = 2)
    private BigDecimal dailyTransferLimit = new BigDecimal("500000.00");

    protected BankAccount() {
    }

    public BankAccount(String accountNumber, UUID customerId, AccountType type, String currency,
                       BigDecimal openingBalance, BigDecimal dailyTransferLimit) {
        this.accountNumber = accountNumber;
        this.customerId = customerId;
        this.type = type;
        this.currency = currency;
        this.balance = money(openingBalance);
        this.dailyTransferLimit = money(dailyTransferLimit);
        this.status = AccountStatus.ACTIVE;
    }

    public void debit(BigDecimal amount) {
        BigDecimal normalized = money(amount);
        ensureActive();
        if (balance.compareTo(normalized) < 0) {
            throw new InsufficientFundsException(accountNumber, normalized, balance);
        }
        this.balance = this.balance.subtract(normalized);
        touch();
    }

    /**
     * Credits are allowed regardless of status: incoming money (including a SAGA
     * compensation) must never be blocked because an account was frozen after the debit.
     */
    public void credit(BigDecimal amount) {
        this.balance = this.balance.add(money(amount));
        touch();
    }

    public void ensureActive() {
        if (status != AccountStatus.ACTIVE) {
            throw new BankException(ErrorCode.ACCOUNT_NOT_ACTIVE,
                    "Account %s is %s and cannot be used".formatted(accountNumber, status));
        }
    }

    public void ensureCurrency(String expected) {
        if (!currency.equalsIgnoreCase(expected)) {
            throw new BankException(ErrorCode.CURRENCY_MISMATCH,
                    "Account %s operates in %s but %s was requested"
                            .formatted(accountNumber, currency, expected));
        }
    }

    public void ensureWithinTransferLimit(BigDecimal amount) {
        if (money(amount).compareTo(dailyTransferLimit) > 0) {
            throw new BankException(ErrorCode.LIMIT_EXCEEDED,
                    "Amount %s exceeds the per-transfer limit %s for account %s"
                            .formatted(amount, dailyTransferLimit, accountNumber));
        }
    }

    public void freeze() {
        this.status = AccountStatus.FROZEN;
        touch();
    }

    public void activate() {
        this.status = AccountStatus.ACTIVE;
        touch();
    }

    public void close() {
        if (balance.signum() != 0) {
            throw new BankException(ErrorCode.ACCOUNT_NOT_ACTIVE,
                    "Account %s cannot be closed with a non-zero balance".formatted(accountNumber));
        }
        this.status = AccountStatus.CLOSED;
        touch();
    }

    public static BigDecimal money(BigDecimal value) {
        return value.setScale(2, RoundingMode.HALF_EVEN);
    }

    public String getAccountNumber() {
        return accountNumber;
    }

    public UUID getCustomerId() {
        return customerId;
    }

    public AccountType getType() {
        return type;
    }

    public AccountStatus getStatus() {
        return status;
    }

    public String getCurrency() {
        return currency;
    }

    public BigDecimal getBalance() {
        return balance;
    }

    public BigDecimal getDailyTransferLimit() {
        return dailyTransferLimit;
    }
}
