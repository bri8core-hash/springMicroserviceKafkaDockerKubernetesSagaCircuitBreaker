package com.bank.frontoffice.clearing.web;

import com.bank.frontoffice.clearing.service.ClearingBusinessRejection;
import com.bank.frontoffice.clearing.service.ClearingTechnicalFailure;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import java.time.Instant;
import java.util.Map;

@RestControllerAdvice
public class ClearingExceptionHandler {

    @ExceptionHandler(ClearingBusinessRejection.class)
    public ResponseEntity<Map<String, Object>> handleRejection(ClearingBusinessRejection ex) {
        return ResponseEntity.unprocessableEntity().body(body(422, "REJECTED", ex.getMessage()));
    }

    @ExceptionHandler(ClearingTechnicalFailure.class)
    public ResponseEntity<Map<String, Object>> handleTechnical(ClearingTechnicalFailure ex) {
        return ResponseEntity.status(ex.getStatus()).body(body(ex.getStatus(), "UNAVAILABLE", ex.getMessage()));
    }

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public ResponseEntity<Map<String, Object>> handleValidation(MethodArgumentNotValidException ex) {
        String message = ex.getBindingResult().getFieldErrors().stream()
                .findFirst()
                .map(error -> error.getField() + ": " + error.getDefaultMessage())
                .orElse("Invalid payload");
        return ResponseEntity.badRequest().body(body(400, "INVALID_REQUEST", message));
    }

    private static Map<String, Object> body(int status, String code, String message) {
        return Map.of(
                "timestamp", Instant.now().toString(),
                "status", status,
                "code", code,
                "message", message == null ? "Unknown error" : message);
    }
}
