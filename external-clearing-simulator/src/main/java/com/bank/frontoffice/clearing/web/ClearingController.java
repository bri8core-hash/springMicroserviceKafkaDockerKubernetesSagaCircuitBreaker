package com.bank.frontoffice.clearing.web;

import com.bank.frontoffice.clearing.service.ClearingService;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

@RestController
@RequestMapping("/api/v1/clearing")
public class ClearingController {

    private final ClearingService clearingService;

    public ClearingController(ClearingService clearingService) {
        this.clearingService = clearingService;
    }

    @PostMapping("/payments")
    public ClearingPaymentResponse submit(
            @RequestHeader("Idempotency-Key") String idempotencyKey,
            @Valid @RequestBody ClearingPaymentRequest request) {
        return clearingService.submit(idempotencyKey, request);
    }

    @GetMapping("/stats")
    public Map<String, Object> stats() {
        return Map.of(
                "decisions", clearingService.decisionCount(),
                "failureRate", clearingService.getFailureRate());
    }

    /** Demo/test hook: change the transient failure probability (0.0 - 1.0). */
    @PostMapping("/chaos")
    public Map<String, Object> chaos(@RequestParam double failureRate) {
        clearingService.setFailureRate(failureRate);
        return Map.of("failureRate", clearingService.getFailureRate());
    }

    /** Demo/test hook: forget idempotency decisions. */
    @PostMapping("/reset")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void reset() {
        clearingService.reset();
    }
}
