package com.bank.frontoffice.payment.web;

import com.bank.frontoffice.common.api.PageResponse;
import com.bank.frontoffice.common.enums.PaymentStatus;
import com.bank.frontoffice.payment.service.PaymentQueryService;
import com.bank.frontoffice.payment.web.dto.PaymentResponse;
import com.bank.frontoffice.payment.web.dto.PaymentStatsResponse;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.UUID;

@RestController
@RequestMapping("/api/payments")
public class PaymentController {

    private final PaymentQueryService paymentQueryService;

    public PaymentController(PaymentQueryService paymentQueryService) {
        this.paymentQueryService = paymentQueryService;
    }

    @GetMapping
    public PageResponse<PaymentResponse> search(
            @RequestParam(required = false) PaymentStatus status,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size) {
        return paymentQueryService.search(status, page, size);
    }

    @GetMapping("/{id}")
    public PaymentResponse get(@PathVariable UUID id) {
        return paymentQueryService.get(id);
    }

    @GetMapping("/by-transfer/{transferId}")
    public PaymentResponse getByTransfer(@PathVariable UUID transferId) {
        return paymentQueryService.getByTransfer(transferId);
    }

    @GetMapping("/stats")
    public PaymentStatsResponse stats() {
        return paymentQueryService.stats();
    }
}
