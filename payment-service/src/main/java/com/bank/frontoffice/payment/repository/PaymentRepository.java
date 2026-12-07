package com.bank.frontoffice.payment.repository;

import com.bank.frontoffice.common.enums.PaymentStatus;
import com.bank.frontoffice.payment.domain.Payment;
import jakarta.persistence.LockModeType;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.Instant;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface PaymentRepository extends JpaRepository<Payment, UUID>, JpaSpecificationExecutor<Payment> {

    Optional<Payment> findByTransferId(UUID transferId);

    boolean existsByTransferId(UUID transferId);

    long countByStatus(PaymentStatus status);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select p from Payment p where p.id = :id")
    Optional<Payment> findByIdForUpdate(@Param("id") UUID id);

    @Query("""
            select p from Payment p
            where p.status = com.bank.frontoffice.common.enums.PaymentStatus.PENDING
              and (p.nextAttemptAt is null or p.nextAttemptAt <= :now)
            order by p.createdAt asc
            """)
    List<Payment> findDue(@Param("now") Instant now, Pageable pageable);

    @Query("""
            select p from Payment p
            where p.status = com.bank.frontoffice.common.enums.PaymentStatus.PROCESSING
              and p.updatedAt < :cutoff
            """)
    List<Payment> findStuck(@Param("cutoff") Instant cutoff);
}
