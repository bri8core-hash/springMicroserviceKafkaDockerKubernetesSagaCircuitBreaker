package com.bank.frontoffice.payment.client;

import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;

/**
 * External clearing house (simulated by external-clearing-simulator in this repo).
 * The payment id is sent as Idempotency-Key so retries can never double-charge.
 */
@FeignClient(name = "clearing-service", url = "${clients.clearing.url:http://localhost:8090}",
        configuration = ClearingFeignConfig.class)
public interface ClearingClient {

    @PostMapping("/api/v1/clearing/payments")
    ClearingResponse submitPayment(@RequestBody ClearingRequest request,
                                   @RequestHeader("Idempotency-Key") String idempotencyKey);
}
