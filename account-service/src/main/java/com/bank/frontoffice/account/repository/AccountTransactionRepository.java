package com.bank.frontoffice.account.repository;

import com.bank.frontoffice.account.domain.AccountTransaction;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.UUID;

public interface AccountTransactionRepository extends JpaRepository<AccountTransaction, UUID> {

    Page<AccountTransaction> findByAccountNumberOrderByCreatedAtDesc(String accountNumber, Pageable pageable);
}
