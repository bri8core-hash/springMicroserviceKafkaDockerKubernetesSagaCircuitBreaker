package com.bank.frontoffice.account.domain;

import com.bank.frontoffice.common.enums.TransferStatus;
import com.bank.frontoffice.common.error.BankException;
import com.bank.frontoffice.common.error.ErrorCode;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class TransferTest {

    private Transfer newTransfer() {
        return new Transfer("TRF1", UUID.randomUUID(), "1000000001", "1000000002",
                "BANK001", "Diya Nair", new BigDecimal("250.00"), "INR", "rent", null);
    }

    @Test
    void happyPathLifecycle() {
        Transfer transfer = newTransfer();
        assertThat(transfer.getStatus()).isEqualTo(TransferStatus.INITIATED);

        transfer.markDebited();
        transfer.markCompleted(UUID.randomUUID(), "CLR-1");

        assertThat(transfer.getStatus()).isEqualTo(TransferStatus.COMPLETED);
        assertThat(transfer.getExternalReference()).isEqualTo("CLR-1");
        assertThat(transfer.getCompletedAt()).isNotNull();
    }

    @Test
    void compensationLifecycle() {
        Transfer transfer = newTransfer();
        transfer.markDebited();

        transfer.markCompensating("clearing rejected");
        assertThat(transfer.getStatus()).isEqualTo(TransferStatus.COMPENSATING);

        transfer.markCompensated();
        assertThat(transfer.getStatus()).isEqualTo(TransferStatus.COMPENSATED);
        assertThat(transfer.getFailureReason()).isEqualTo("clearing rejected");
    }

    @Test
    void cannotCompleteTransferThatWasNotDebited() {
        Transfer transfer = newTransfer();

        assertThatThrownBy(() -> transfer.markCompleted(UUID.randomUUID(), "CLR-1"))
                .isInstanceOf(BankException.class)
                .extracting(ex -> ((BankException) ex).code())
                .isEqualTo(ErrorCode.INVALID_TRANSFER_STATE.code());
    }

    @Test
    void cannotCompensateTwice() {
        Transfer transfer = newTransfer();
        transfer.markDebited();
        transfer.markCompensating("first");
        transfer.markCompensated();

        assertThatThrownBy(() -> transfer.markCompensating("second"))
                .isInstanceOf(BankException.class);
    }

    @Test
    void cannotMarkCompletedTransferFailed() {
        Transfer transfer = newTransfer();
        transfer.markDebited();
        transfer.markCompleted(UUID.randomUUID(), "CLR-1");

        assertThatThrownBy(() -> transfer.markFailed("late failure"))
                .isInstanceOf(BankException.class);
        assertThat(transfer.getStatus()).isEqualTo(TransferStatus.COMPLETED);
    }
}
