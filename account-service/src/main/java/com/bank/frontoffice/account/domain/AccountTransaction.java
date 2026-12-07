package com.bank.frontoffice.account.domain;

import com.bank.frontoffice.common.enums.TransactionType;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Index;
import jakarta.persistence.Table;

import java.math.BigDecimal;
import java.util.UUID;

@Entity
@Table(name = "account_transaction", indexes = {
        @Index(name = "ix_txn_account", columnList = "account_number, created_at"),
        @Index(name = "ix_txn_transfer", columnList = "transfer_id")
})
public class AccountTransaction extends BaseEntity {

    @Column(name = "account_id", nullable = false, length = 36)
    private UUID accountId;

    @Column(name = "account_number", nullable = false, length = 20)
    private String accountNumber;

    @Enumerated(EnumType.STRING)
    @Column(name = "txn_type", nullable = false, length = 30)
    private TransactionType type;

    @Column(name = "amount", nullable = false, precision = 19, scale = 2)
    private BigDecimal amount;

    @Column(name = "balance_after", nullable = false, precision = 19, scale = 2)
    private BigDecimal balanceAfter;

    @Column(name = "reference", nullable = false, length = 40)
    private String reference;

    @Column(name = "description", length = 255)
    private String description;

    @Column(name = "transfer_id", length = 36)
    private UUID transferId;

    protected AccountTransaction() {
    }

    public AccountTransaction(UUID accountId, String accountNumber, TransactionType type, BigDecimal amount,
                              BigDecimal balanceAfter, String reference, String description, UUID transferId) {
        this.accountId = accountId;
        this.accountNumber = accountNumber;
        this.type = type;
        this.amount = amount;
        this.balanceAfter = balanceAfter;
        this.reference = reference;
        this.description = description;
        this.transferId = transferId;
    }

    public UUID getAccountId() {
        return accountId;
    }

    public String getAccountNumber() {
        return accountNumber;
    }

    public TransactionType getType() {
        return type;
    }

    public BigDecimal getAmount() {
        return amount;
    }

    public BigDecimal getBalanceAfter() {
        return balanceAfter;
    }

    public String getReference() {
        return reference;
    }

    public String getDescription() {
        return description;
    }

    public UUID getTransferId() {
        return transferId;
    }
}
