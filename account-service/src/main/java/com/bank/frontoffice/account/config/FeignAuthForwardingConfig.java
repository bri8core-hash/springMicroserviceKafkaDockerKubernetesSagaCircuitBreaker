package com.bank.frontoffice.account.config;

import com.bank.frontoffice.common.security.SecurityClaims;
import feign.RequestInterceptor;
import jakarta.servlet.http.HttpServletRequest;
import org.slf4j.MDC;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.util.StringUtils;
import org.springframework.web.context.request.RequestContextHolder;
import org.springframework.web.context.request.ServletRequestAttributes;

/**
 * Propagates the caller's bearer token and correlation id to downstream Feign calls.
 * Without this the payment-service would reject the lookup with 401.
 */
@Configuration
public class FeignAuthForwardingConfig {

    @Bean
    public RequestInterceptor authForwardingInterceptor() {
        return template -> {
            String correlationId = MDC.get("correlationId");
            if (!StringUtils.hasText(correlationId)) {
                correlationId = currentCorrelationId();
            }
            if (StringUtils.hasText(correlationId)) {
                template.header(SecurityClaims.HEADER_CORRELATION_ID, correlationId);
            }

            String authorization = currentAuthorization();
            if (StringUtils.hasText(authorization)) {
                template.header("Authorization", authorization);
            }
        };
    }

    private static String currentAuthorization() {
        HttpServletRequest request = currentRequest();
        return request == null ? null : request.getHeader("Authorization");
    }

    private static String currentCorrelationId() {
        HttpServletRequest request = currentRequest();
        return request == null ? null : request.getHeader(SecurityClaims.HEADER_CORRELATION_ID);
    }

    private static HttpServletRequest currentRequest() {
        if (RequestContextHolder.getRequestAttributes() instanceof ServletRequestAttributes attributes) {
            return attributes.getRequest();
        }
        return null;
    }
}
