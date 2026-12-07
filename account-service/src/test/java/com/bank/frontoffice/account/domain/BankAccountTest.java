package com.bank.frontoffice.account.domain;

import com.bank.frontoffice.common.enums.AccountStatus;
import com.bank.frontoffice.common.enums.AccountType;
import com.bank.frontoffice.common.error.BankException;
import com.bank.frontoffice.common.error.ErrorCode;
import com.bank.frontoffice.common.error.InsufficientFundsException;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class BankAccountTest {

    private BankAccount account(String balance) {
        return new BankAccount("1000000001", UUID.randomUUID(), AccountType.SAVINGS, "INR",
                new BigDecimal(balance), new BigDecimal("10000.00"));
    }

    @Test
    void debitReducesBalanceAndRoundsToTwoDecimals() {
        BankAccount account = account("1000.00");

        account.debit(new BigDecimal("250.505"));

        assertThat(account.getBalance()).isEqualByComparingTo("749.50");
    }

    @Test
    void debitRejectsAmountAboveBalance() {
        BankAccount account = account("100.00");

        assertThatThrownBy(() -> account.debit(new BigDecimal("100.01")))
                .isInstanceOf(InsufficientFundsException.class)
                .hasMessageContaining("1000000001");
        assertThat(account.getBalance()).isEqualByComparingTo("100.00");
    }

    @Test
    void creditAddsMoney() {
        BankAccount account = account("10.00");

        account.credit(new BigDecimal("2.345"));

        assertThat(account.getBalance()).isEqualByComparingTo("12.34");
    }

    @Test
    void frozenAccountCannotBeDebited() {
        BankAccount account = account("500.00");
        account.freeze();

        assertThatThrownBy(() -> account.debit(BigDecimal.ONE))
                .isInstanceOf(BankException.class)
                .extracting(ex -> ((BankException) ex).code())
                .isEqualTo(ErrorCode.ACCOUNT_NOT_ACTIVE.code());
        assertThat(account.getStatus()).isEqualTo(AccountStatus.FROZEN);
    }

    @Test
    void currencyMismatchIsRejected() {
        BankAccount account = account("500.00");

        assertThatThrownBy(() -> account.ensureCurrency("USD"))
                .isInstanceOf(BankException.class)
                .extracting(ex -> ((BankException) ex).code())
                .isEqualTo(ErrorCode.CURRENCY_MISMATCH.code());
    }

    @Test
    void transferLimitIsEnforced() {
        BankAccount account = account("50000.00");

        assertThatThrownBy(() -> account.ensureWithinTransferLimit(new BigDecimal("10000.01")))
                .isInstanceOf(BankException.class)
                .extracting(ex -> ((BankException) ex).code())
                .isEqualTo(ErrorCode.LIMIT_EXCEEDED.code());
        account.ensureWithinTransferLimit(new BigDecimal("10000.00"));
    }

    @Test
    void closeRequiresZeroBalance() {
        BankAccount account = account("1.00");

        assertThatThrownBy(account::close).isInstanceOf(BankException.class);

        account.debit(BigDecimal.ONE);
        account.close();
        assertThat(account.getStatus()).isEqualTo(AccountStatus.CLOSED);
    }
}
