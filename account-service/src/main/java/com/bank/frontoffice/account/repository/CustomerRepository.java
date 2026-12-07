package com.bank.frontoffice.account.repository;

import com.bank.frontoffice.account.domain.Customer;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.Optional;
import java.util.UUID;

public interface CustomerRepository extends JpaRepository<Customer, UUID> {

    Optional<Customer> findByCustomerNumber(String customerNumber);

    boolean existsByEmailIgnoreCase(String email);

    boolean existsByCustomerNumber(String customerNumber);

    @Query("""
            select c from Customer c
            where (:q is null
                   or lower(c.firstName) like lower(concat('%', :q, '%'))
                   or lower(c.lastName) like lower(concat('%', :q, '%'))
                   or lower(c.email) like lower(concat('%', :q, '%'))
                   or lower(c.customerNumber) like lower(concat('%', :q, '%'))
                   or c.phone like concat('%', :q, '%'))
            """)
    Page<Customer> search(@Param("q") String query, Pageable pageable);
}
