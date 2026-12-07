package com.bank.frontoffice.account.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Index;
import jakarta.persistence.Table;

import java.time.LocalDate;

@Entity
@Table(name = "customer", indexes = {
        @Index(name = "ix_customer_number", columnList = "customer_number", unique = true),
        @Index(name = "ix_customer_email", columnList = "email", unique = true),
        @Index(name = "ix_customer_last_name", columnList = "last_name")
})
public class Customer extends BaseEntity {

    @Column(name = "customer_number", nullable = false, length = 20, unique = true)
    private String customerNumber;

    @Column(name = "first_name", nullable = false, length = 80)
    private String firstName;

    @Column(name = "last_name", nullable = false, length = 80)
    private String lastName;

    @Column(name = "email", nullable = false, length = 160, unique = true)
    private String email;

    @Column(name = "phone", nullable = false, length = 20)
    private String phone;

    @Column(name = "national_id", length = 30)
    private String nationalId;

    @Column(name = "date_of_birth")
    private LocalDate dateOfBirth;

    @Column(name = "address_line", length = 255)
    private String addressLine;

    @Enumerated(EnumType.STRING)
    @Column(name = "status", nullable = false, length = 20)
    private CustomerStatus status = CustomerStatus.ACTIVE;

    protected Customer() {
    }

    public Customer(String customerNumber, String firstName, String lastName, String email, String phone,
                    String nationalId, LocalDate dateOfBirth, String addressLine) {
        this.customerNumber = customerNumber;
        this.firstName = firstName;
        this.lastName = lastName;
        this.email = email;
        this.phone = phone;
        this.nationalId = nationalId;
        this.dateOfBirth = dateOfBirth;
        this.addressLine = addressLine;
        this.status = CustomerStatus.ACTIVE;
    }

    public void updateProfile(String firstName, String lastName, String email, String phone,
                              String nationalId, LocalDate dateOfBirth, String addressLine) {
        this.firstName = firstName;
        this.lastName = lastName;
        this.email = email;
        this.phone = phone;
        this.nationalId = nationalId;
        this.dateOfBirth = dateOfBirth;
        this.addressLine = addressLine;
        touch();
    }

    public void block() {
        this.status = CustomerStatus.BLOCKED;
        touch();
    }

    public void activate() {
        this.status = CustomerStatus.ACTIVE;
        touch();
    }

    public String getCustomerNumber() {
        return customerNumber;
    }

    public String getFirstName() {
        return firstName;
    }

    public String getLastName() {
        return lastName;
    }

    public String getFullName() {
        return firstName + " " + lastName;
    }

    public String getEmail() {
        return email;
    }

    public String getPhone() {
        return phone;
    }

    public String getNationalId() {
        return nationalId;
    }

    public LocalDate getDateOfBirth() {
        return dateOfBirth;
    }

    public String getAddressLine() {
        return addressLine;
    }

    public CustomerStatus getStatus() {
        return status;
    }
}
