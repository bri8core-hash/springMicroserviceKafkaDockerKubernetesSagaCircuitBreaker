package com.bank.frontoffice.account.web;

import com.bank.frontoffice.account.client.PaymentQueryResult;
import com.bank.frontoffice.account.service.PaymentQueryService;
import com.bank.frontoffice.account.service.TransferService;
import com.bank.frontoffice.account.web.dto.CreateTransferRequest;
import com.bank.frontoffice.account.web.dto.TransferResponse;
import com.bank.frontoffice.common.api.PageResponse;
import com.bank.frontoffice.common.enums.TransferStatus;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.net.URI;
import java.util.UUID;

@RestController
@RequestMapping("/api/transfers")
public class TransferController {

    private final TransferService transferService;
    private final PaymentQueryService paymentQueryService;

    public TransferController(TransferService transferService, PaymentQueryService paymentQueryService) {
        this.transferService = transferService;
        this.paymentQueryService = paymentQueryService;
    }

    @PostMapping
    @PreAuthorize("hasAnyRole('TELLER','MANAGER','ADMIN')")
    public ResponseEntity<TransferResponse> initiate(
            @Valid @RequestBody CreateTransferRequest request,
            @RequestHeader(value = "Idempotency-Key", required = false) String idempotencyKey) {
        TransferResponse created = transferService.initiate(request, idempotencyKey);
        return ResponseEntity.created(URI.create("/api/transfers/" + created.id())).body(created);
    }

    @GetMapping("/{id}")
    public TransferResponse get(@PathVariable UUID id) {
        return transferService.get(id);
    }

    @GetMapping
    public PageResponse<TransferResponse> search(
            @RequestParam(required = false) TransferStatus status,
            @RequestParam(required = false) String accountNumber,
            @RequestParam(defaultValue = "0") int page,
            @RequestParam(defaultValue = "20") int size) {
        return transferService.search(status, accountNumber, page, size);
    }

    /**
     * Enriches the transfer with the live payment state through Feign. Returns a degraded
     * (available=false) payload instead of failing when payment-service is unhealthy.
     */
    @GetMapping("/{id}/payment")
    public PaymentQueryResult paymentStatus(@PathVariable UUID id) {
        transferService.get(id);
        return paymentQueryService.lookup(id);
    }
}
