package com.bank.frontoffice.account.config;

import com.bank.frontoffice.common.api.ApiError;
import com.bank.frontoffice.common.security.SecurityClaims;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.slf4j.MDC;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.time.Instant;

/**
 * Writes the same {@link ApiError} contract for security failures as the MVC exception
 * handler does, so clients never have to parse two different error shapes.
 */
@Component
public class SecurityErrorWriter {

    private final ObjectMapper objectMapper;

    public SecurityErrorWriter(ObjectMapper objectMapper) {
        this.objectMapper = objectMapper;
    }

    public void write(HttpServletRequest request, HttpServletResponse response, int status,
                      String error, String code, String message) throws IOException {
        ApiError body = new ApiError(
                Instant.now(),
                status,
                error,
                code,
                message,
                request.getRequestURI(),
                MDC.get("traceId"),
                MDC.get("correlationId"),
                java.util.List.of());
        response.setStatus(status);
        response.setContentType(MediaType.APPLICATION_JSON_VALUE);
        response.setCharacterEncoding("UTF-8");
        String correlationId = MDC.get("correlationId");
        if (correlationId != null) {
            response.setHeader(SecurityClaims.HEADER_CORRELATION_ID, correlationId);
        }
        objectMapper.writeValue(response.getOutputStream(), body);
    }
}
