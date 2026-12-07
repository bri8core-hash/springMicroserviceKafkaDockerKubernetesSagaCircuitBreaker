package com.bank.frontoffice.account.web.dto;

import com.bank.frontoffice.account.domain.Customer;
import com.bank.frontoffice.account.domain.CustomerStatus;

import java.time.Instant;
import java.time.LocalDate;
import java.util.UUID;

public record CustomerResponse(
        UUID id,
        String customerNumber,
        String fullName,
        String firstName,
        String lastName,
        String email,
        String phone,
        String nationalId,
        LocalDate dateOfBirth,
        String addressLine,
        CustomerStatus status,
        Instant createdAt) {

    public static CustomerResponse from(Customer customer) {
        return new CustomerResponse(
                customer.getId(),
                customer.getCustomerNumber(),
                customer.getFullName(),
                customer.getFirstName(),
                customer.getLastName(),
                customer.getEmail(),
                customer.getPhone(),
                customer.getNationalId(),
                customer.getDateOfBirth(),
                customer.getAddressLine(),
                customer.getStatus(),
                customer.getCreatedAt());
    }
}
