package com.bank.frontoffice.gateway.config;

import com.bank.frontoffice.common.security.SecurityClaims;
import org.slf4j.MDC;
import org.springframework.core.Ordered;
import org.springframework.http.HttpHeaders;
import org.springframework.http.server.reactive.ServerHttpRequest;
import org.springframework.http.server.reactive.ServerHttpRequestDecorator;
import org.springframework.stereotype.Component;
import org.springframework.util.StringUtils;
import org.springframework.web.server.ServerWebExchange;
import org.springframework.web.server.WebFilter;
import org.springframework.web.server.WebFilterChain;
import reactor.core.publisher.Mono;

import java.util.UUID;

/**
 * Creates/propagates the correlation id at the edge and echoes it to the browser so
 * support can correlate a UI report with service logs and the SAGA trail.
 *
 * <p>A {@link WebFilter} (not a gateway {@link org.springframework.cloud.gateway.filter.GlobalFilter})
 * so the id is already present when Spring Security writes a 401/403 body. The request is
 * wrapped in a decorator because the headers of a request that has passed through the
 * security filter chain can be read-only.</p>
 */
@Component
public class CorrelationIdWebFilter implements WebFilter, Ordered {

    @Override
    public Mono<Void> filter(ServerWebExchange exchange, WebFilterChain chain) {
        String correlationId = exchange.getRequest().getHeaders()
                .getFirst(SecurityClaims.HEADER_CORRELATION_ID);
        if (!StringUtils.hasText(correlationId)) {
            correlationId = UUID.randomUUID().toString();
        }
        final String resolved = correlationId;

        HttpHeaders headers = new HttpHeaders();
        headers.putAll(exchange.getRequest().getHeaders());
        headers.set(SecurityClaims.HEADER_CORRELATION_ID, resolved);

        ServerHttpRequest request = new ServerHttpRequestDecorator(exchange.getRequest()) {
            @Override
            public HttpHeaders getHeaders() {
                return headers;
            }
        };
        exchange.getResponse().getHeaders().set(SecurityClaims.HEADER_CORRELATION_ID, resolved);

        MDC.put("correlationId", resolved);
        return chain.filter(exchange.mutate().request(request).build())
                .doFinally(signal -> MDC.remove("correlationId"));
    }

    @Override
    public int getOrder() {
        return Ordered.HIGHEST_PRECEDENCE;
    }
}
