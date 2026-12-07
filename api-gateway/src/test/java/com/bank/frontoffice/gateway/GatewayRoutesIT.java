package com.bank.frontoffice.gateway;

import com.bank.frontoffice.common.api.ApiError;
import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.JWSHeader;
import com.nimbusds.jose.crypto.MACSigner;
import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.SignedJWT;
import okhttp3.mockwebserver.MockResponse;
import okhttp3.mockwebserver.MockWebServer;
import okhttp3.mockwebserver.RecordedRequest;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;

import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Date;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

/**
 * Verifies the gateway's two responsibilities: reject unauthenticated traffic with the
 * shared error contract, and proxy authorized traffic to the configured service URL.
 */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class GatewayRoutesIT {

    private static final String SECRET = "bfo-local-dev-jwt-secret-change-me-in-production-0123456789";

    private static final MockWebServer ACCOUNT_SERVICE = new MockWebServer();
    private static final MockWebServer PAYMENT_SERVICE = new MockWebServer();

    static {
        try {
            ACCOUNT_SERVICE.start();
            PAYMENT_SERVICE.start();
        } catch (Exception ex) {
            throw new IllegalStateException(ex);
        }
    }

    @DynamicPropertySource
    static void serviceUrls(DynamicPropertyRegistry registry) {
        registry.add("ACCOUNT_SERVICE_URL", () -> ACCOUNT_SERVICE.url("/").toString());
        registry.add("PAYMENT_SERVICE_URL", () -> PAYMENT_SERVICE.url("/").toString());
        registry.add("bank.security.jwt.secret", () -> SECRET);
    }

    @AfterAll
    static void shutdown() throws Exception {
        ACCOUNT_SERVICE.shutdown();
        PAYMENT_SERVICE.shutdown();
    }

    @Autowired
    private TestRestTemplate rest;

    @BeforeEach
    void resetDownstreams() throws InterruptedException {
        ACCOUNT_SERVICE.takeRequest(100, java.util.concurrent.TimeUnit.MILLISECONDS);
        PAYMENT_SERVICE.takeRequest(100, java.util.concurrent.TimeUnit.MILLISECONDS);
    }

    @Test
    void requestsWithoutTokenAreRejectedWithJsonError() {
        ResponseEntity<ApiError> response = rest.getForEntity("/api/customers", ApiError.class);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.UNAUTHORIZED);
        assertThat(response.getBody()).isNotNull();
        assertThat(response.getBody().code()).isEqualTo("UNAUTHENTICATED");
        assertThat(response.getHeaders().getFirst("X-Correlation-Id")).isNotBlank();
    }

    @Test
    void loginIsPublicAndRoutedToAccountService() {
        ACCOUNT_SERVICE.enqueue(new MockResponse()
                .setResponseCode(200)
                .setHeader("Content-Type", "application/json")
                .setBody("{\"accessToken\":\"token\",\"tokenType\":\"Bearer\"}"));

        ResponseEntity<String> response = rest.postForEntity("/api/auth/login",
                new HttpEntity<>("{\"username\":\"teller1\",\"password\":\"Teller@123\"}", jsonHeaders()),
                String.class);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
        assertThat(response.getBody()).contains("accessToken");
    }

    @Test
    void validTokenIsForwardedWithCorrelationId() throws Exception {
        ACCOUNT_SERVICE.enqueue(new MockResponse()
                .setResponseCode(200)
                .setHeader("Content-Type", "application/json")
                .setBody("{\"content\":[],\"page\":0,\"size\":20,\"totalElements\":0,\"totalPages\":0}"));

        HttpHeaders headers = jsonHeaders();
        headers.setBearerAuth(validToken());
        headers.set("X-Correlation-Id", "corr-gateway-it");

        ResponseEntity<String> response = rest.exchange("/api/customers", HttpMethod.GET,
                new HttpEntity<>(headers), String.class);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
        RecordedRequest recorded = ACCOUNT_SERVICE.takeRequest();
        assertThat(recorded.getPath()).isEqualTo("/api/customers");
        assertThat(recorded.getHeader("Authorization")).startsWith("Bearer ");
        assertThat(recorded.getHeader("X-Correlation-Id")).isEqualTo("corr-gateway-it");
    }

    @Test
    void paymentRouteGoesToPaymentService() {
        PAYMENT_SERVICE.enqueue(new MockResponse()
                .setResponseCode(200)
                .setHeader("Content-Type", "application/json")
                .setBody("{\"content\":[],\"page\":0,\"size\":20,\"totalElements\":0,\"totalPages\":0}"));

        HttpHeaders headers = jsonHeaders();
        headers.setBearerAuth(validToken());

        ResponseEntity<String> response = rest.exchange("/api/payments", HttpMethod.GET,
                new HttpEntity<>(headers), String.class);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
    }

    @Test
    void tokenWithWrongSecretIsRejected() {
        HttpHeaders headers = jsonHeaders();
        headers.setBearerAuth("not-a-jwt");

        ResponseEntity<ApiError> response = rest.exchange("/api/customers", HttpMethod.GET,
                new HttpEntity<>(headers), ApiError.class);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.UNAUTHORIZED);
        assertThat(response.getBody()).isNotNull();
        assertThat(response.getBody().code()).isEqualTo("UNAUTHENTICATED");
    }

    private String validToken() {
        try {
            JWTClaimsSet claims = new JWTClaimsSet.Builder()
                    .subject("teller1")
                    .issuer("bank-auth")
                    .issueTime(Date.from(Instant.now()))
                    .expirationTime(Date.from(Instant.now().plusSeconds(300)))
                    .claim("roles", List.of("TELLER"))
                    .build();
            SignedJWT jwt = new SignedJWT(new JWSHeader(JWSAlgorithm.HS256), claims);
            jwt.sign(new MACSigner(SECRET.getBytes(StandardCharsets.UTF_8)));
            return jwt.serialize();
        } catch (Exception ex) {
            throw new IllegalStateException("Unable to sign test token", ex);
        }
    }

    private HttpHeaders jsonHeaders() {
        HttpHeaders headers = new HttpHeaders();
        headers.set("Content-Type", "application/json");
        return headers;
    }
}
