package com.bank.frontoffice.account.service;

import com.bank.frontoffice.account.domain.Customer;
import com.bank.frontoffice.account.repository.CustomerRepository;
import com.bank.frontoffice.account.web.dto.CustomerRequest;
import com.bank.frontoffice.account.web.dto.CustomerResponse;
import com.bank.frontoffice.common.api.PageResponse;
import com.bank.frontoffice.common.error.ConflictException;
import com.bank.frontoffice.common.error.ResourceNotFoundException;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.security.SecureRandom;
import java.util.UUID;

@Service
public class CustomerService {

    private static final SecureRandom RANDOM = new SecureRandom();

    private final CustomerRepository customerRepository;

    public CustomerService(CustomerRepository customerRepository) {
        this.customerRepository = customerRepository;
    }

    @Transactional(readOnly = true)
    public PageResponse<CustomerResponse> search(String query, int page, int size) {
        Pageable pageable = PageRequest.of(Math.max(0, page), Math.min(Math.max(size, 1), 100),
                Sort.by(Sort.Direction.DESC, "createdAt"));
        String normalized = query == null || query.isBlank() ? null : query.trim();
        Page<Customer> result = customerRepository.search(normalized, pageable);
        return PageResponse.of(result.map(CustomerResponse::from).getContent(), result.getNumber(),
                result.getSize(), result.getTotalElements());
    }

    @Transactional(readOnly = true)
    public CustomerResponse get(UUID id) {
        return CustomerResponse.from(requireCustomer(id));
    }

    @Transactional(readOnly = true)
    public CustomerResponse getByNumber(String customerNumber) {
        return CustomerResponse.from(customerRepository.findByCustomerNumber(customerNumber)
                .orElseThrow(() -> new ResourceNotFoundException("Customer", customerNumber)));
    }

    @Transactional
    public CustomerResponse create(CustomerRequest request) {
        String email = request.email().trim().toLowerCase();
        if (customerRepository.existsByEmailIgnoreCase(email)) {
            throw new ConflictException("A customer with email %s already exists".formatted(email));
        }
        String customerNumber = nextCustomerNumber();
        Customer customer = new Customer(
                customerNumber,
                request.firstName().trim(),
                request.lastName().trim(),
                email,
                request.phone().trim(),
                request.nationalId(),
                request.dateOfBirth(),
                request.addressLine());
        return CustomerResponse.from(customerRepository.save(customer));
    }

    @Transactional
    public CustomerResponse update(UUID id, CustomerRequest request) {
        Customer customer = requireCustomer(id);
        String email = request.email().trim().toLowerCase();
        if (!customer.getEmail().equalsIgnoreCase(email) && customerRepository.existsByEmailIgnoreCase(email)) {
            throw new ConflictException("A customer with email %s already exists".formatted(email));
        }
        customer.updateProfile(
                request.firstName().trim(),
                request.lastName().trim(),
                email,
                request.phone().trim(),
                request.nationalId(),
                request.dateOfBirth(),
                request.addressLine());
        return CustomerResponse.from(customer);
    }

    @Transactional
    public CustomerResponse changeStatus(UUID id, boolean active) {
        Customer customer = requireCustomer(id);
        if (active) {
            customer.activate();
        } else {
            customer.block();
        }
        return CustomerResponse.from(customer);
    }

    @Transactional(readOnly = true)
    public Customer requireCustomer(UUID id) {
        return customerRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Customer", id.toString()));
    }

    private String nextCustomerNumber() {
        for (int attempt = 0; attempt < 20; attempt++) {
            String candidate = "CUS" + (1_000_000 + RANDOM.nextInt(9_000_000));
            if (!customerRepository.existsByCustomerNumber(candidate)) {
                return candidate;
            }
        }
        throw new IllegalStateException("Unable to allocate a unique customer number");
    }
}
