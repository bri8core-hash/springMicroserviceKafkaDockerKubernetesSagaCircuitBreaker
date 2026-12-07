package com.bank.frontoffice.gateway.config;

import com.bank.frontoffice.common.api.ApiError;
import com.bank.frontoffice.common.security.SecurityClaims;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.core.io.buffer.DataBuffer;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.server.reactive.ServerHttpResponse;
import org.springframework.stereotype.Component;
import reactor.core.publisher.Mono;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.List;

/**
 * Renders the shared {@link ApiError} JSON contract from the reactive gateway, mirroring
 * the MVC error shape used by the downstream services.
 */
@Component
public class ReactiveSecurityErrorWriter {

    private final ObjectMapper objectMapper;

    public ReactiveSecurityErrorWriter(ObjectMapper objectMapper) {
        this.objectMapper = objectMapper;
    }

    public Mono<Void> write(ServerHttpResponse response, HttpStatus status, String code, String message) {
        String correlationId = response.getHeaders().getFirst(SecurityClaims.HEADER_CORRELATION_ID);
        ApiError body = new ApiError(
                Instant.now(),
                status.value(),
                status.getReasonPhrase(),
                code,
                message,
                null,
                null,
                correlationId,
                List.of());
        response.setStatusCode(status);
        response.getHeaders().setContentType(MediaType.APPLICATION_JSON);
        byte[] bytes = serialize(body);
        DataBuffer buffer = response.bufferFactory().wrap(bytes);
        return response.writeWith(Mono.just(buffer));
    }

    private byte[] serialize(ApiError body) {
        try {
            return objectMapper.writeValueAsBytes(body);
        } catch (JsonProcessingException ex) {
            return ("{\"status\":%d,\"code\":\"%s\"}".formatted(body.status(), body.code()))
                    .getBytes(StandardCharsets.UTF_8);
        }
    }
}
