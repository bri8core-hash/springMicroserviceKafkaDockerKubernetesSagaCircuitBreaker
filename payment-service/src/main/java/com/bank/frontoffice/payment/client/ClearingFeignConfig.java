package com.bank.frontoffice.payment.client;

import feign.Request;
import feign.Retryer;
import feign.Util;
import feign.codec.ErrorDecoder;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

import java.nio.charset.StandardCharsets;

/**
 * Translates HTTP failures into domain exceptions so the resilience4j policy can make a
 * meaningful decision: 4xx = business rejection (do not retry), 5xx/IO = transient.
 */
@Configuration
public class ClearingFeignConfig {

    @Bean
    public ErrorDecoder clearingErrorDecoder() {
        return (methodKey, response) -> {
            String body = readBody(response);
            String detail = "%s returned HTTP %d: %s".formatted(methodKey, response.status(), body);
            if (response.status() >= 400 && response.status() < 500) {
                return new ClearingRejectedException(detail);
            }
            return new ClearingUnavailableException(detail);
        };
    }

    /**
     * Feign must not retry on its own: retries are owned by resilience4j and the SAGA
     * attempt counter, both of which honour the idempotency key.
     */
    @Bean
    public Retryer feignRetryer() {
        return Retryer.NEVER_RETRY;
    }

    @Bean
    public Request.Options clearingRequestOptions() {
        return new Request.Options(2000, 2500);
    }

    private static String readBody(feign.Response response) {
        try {
            if (response.body() == null) {
                return "<empty>";
            }
            String body = Util.toString(response.body().asReader(StandardCharsets.UTF_8));
            return body.length() > 500 ? body.substring(0, 500) : body;
        } catch (Exception ex) {
            return "<unreadable>";
        }
    }
}
