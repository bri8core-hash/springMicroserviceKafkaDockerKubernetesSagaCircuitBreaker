package com.bank.frontoffice.payment.service;

import com.bank.frontoffice.common.api.PageResponse;
import com.bank.frontoffice.common.enums.PaymentStatus;
import com.bank.frontoffice.common.error.ResourceNotFoundException;
import com.bank.frontoffice.payment.domain.Payment;
import com.bank.frontoffice.payment.repository.PaymentRepository;
import com.bank.frontoffice.payment.web.dto.PaymentResponse;
import com.bank.frontoffice.payment.web.dto.PaymentStatsResponse;
import jakarta.persistence.criteria.Predicate;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

@Service
public class PaymentQueryService {

    private final PaymentRepository paymentRepository;

    public PaymentQueryService(PaymentRepository paymentRepository) {
        this.paymentRepository = paymentRepository;
    }

    @Transactional(readOnly = true)
    public PageResponse<PaymentResponse> search(PaymentStatus status, int page, int size) {
        Pageable pageable = PageRequest.of(Math.max(0, page), Math.min(Math.max(size, 1), 100),
                Sort.by(Sort.Direction.DESC, "createdAt"));
        Specification<Payment> specification = (root, query, cb) -> {
            List<Predicate> predicates = new ArrayList<>();
            if (status != null) {
                predicates.add(cb.equal(root.get("status"), status));
            }
            return cb.and(predicates.toArray(Predicate[]::new));
        };
        Page<Payment> result = paymentRepository.findAll(specification, pageable);
        return PageResponse.of(result.map(PaymentResponse::from).getContent(), result.getNumber(),
                result.getSize(), result.getTotalElements());
    }

    @Transactional(readOnly = true)
    public PaymentResponse get(UUID paymentId) {
        return PaymentResponse.from(require(paymentId));
    }

    @Transactional(readOnly = true)
    public PaymentResponse getByTransfer(UUID transferId) {
        return paymentRepository.findByTransferId(transferId)
                .map(PaymentResponse::from)
                .orElseThrow(() -> new ResourceNotFoundException("Payment for transfer", transferId.toString()));
    }

    @Transactional(readOnly = true)
    public PaymentStatsResponse stats() {
        return new PaymentStatsResponse(
                paymentRepository.count(),
                paymentRepository.countByStatus(PaymentStatus.PENDING),
                paymentRepository.countByStatus(PaymentStatus.PROCESSING),
                paymentRepository.countByStatus(PaymentStatus.SUCCESS),
                paymentRepository.countByStatus(PaymentStatus.FAILED));
    }

    private Payment require(UUID paymentId) {
        return paymentRepository.findById(paymentId)
                .orElseThrow(() -> new ResourceNotFoundException("Payment", paymentId.toString()));
    }
}
