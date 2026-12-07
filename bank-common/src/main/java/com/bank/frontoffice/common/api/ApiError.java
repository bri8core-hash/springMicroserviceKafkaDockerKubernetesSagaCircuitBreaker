package com.bank.frontoffice.common.api;

import java.time.Instant;
import java.util.List;

/**
 * Canonical error payload returned by every service.
 *
 * @param timestamp     time the error was produced (UTC)
 * @param status        HTTP status code
 * @param error         HTTP reason phrase
 * @param code          stable, machine readable application error code
 * @param message       human readable message (safe to display)
 * @param path          request path
 * @param traceId       Zipkin/Micrometer trace id when available
 * @param correlationId correlation id supplied by the caller (or generated)
 * @param fieldErrors   bean validation failures, empty when not applicable
 */
public record ApiError(
        Instant timestamp,
        int status,
        String error,
        String code,
        String message,
        String path,
        String traceId,
        String correlationId,
        List<FieldErrorDetail> fieldErrors) {

    public ApiError {
        fieldErrors = fieldErrors == null ? List.of() : List.copyOf(fieldErrors);
    }

    public static ApiError of(int status, String error, String code, String message, String path) {
        return new ApiError(Instant.now(), status, error, code, message, path, null, null, List.of());
    }

    public ApiError withDiagnostics(String traceId, String correlationId, List<FieldErrorDetail> fields) {
        return new ApiError(timestamp, status, error, code, message, path, traceId, correlationId, fields);
    }
}
