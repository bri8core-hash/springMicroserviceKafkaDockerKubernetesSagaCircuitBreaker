package com.bank.frontoffice.account.client;

import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;

import java.util.UUID;

/**
 * Declarative HTTP client to payment-service. The URL is configurable so the same code
 * works locally, in docker-compose and in Kubernetes.
 */
@FeignClient(name = "payment-service", url = "${clients.payment.url:http://localhost:8082}")
public interface PaymentServiceClient {

    @GetMapping("/api/payments/by-transfer/{transferId}")
    PaymentStatusView getByTransfer(@PathVariable("transferId") UUID transferId);
}
