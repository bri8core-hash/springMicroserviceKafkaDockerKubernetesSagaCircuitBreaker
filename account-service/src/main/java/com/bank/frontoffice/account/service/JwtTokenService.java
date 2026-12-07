package com.bank.frontoffice.account.service;

import com.bank.frontoffice.account.domain.AppUser;
import com.bank.frontoffice.common.security.SecurityClaims;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
import java.time.Instant;
import java.util.Date;
import java.util.List;
import java.util.UUID;

/**
 * Issues the HS256 access tokens consumed by the gateway and the resource servers.
 */
@Service
public class JwtTokenService {

    private final SecretKey signingKey;
    private final String issuer;
    private final String audience;
    private final long ttlSeconds;

    public JwtTokenService(
            @Value("${bank.security.jwt.secret}") String secret,
            @Value("${bank.security.jwt.issuer:bank-auth}") String issuer,
            @Value("${bank.security.jwt.audience:bank-frontoffice}") String audience,
            @Value("${bank.security.jwt.ttl-seconds:3600}") long ttlSeconds) {
        byte[] bytes = secret.getBytes(StandardCharsets.UTF_8);
        if (bytes.length < 32) {
            throw new IllegalArgumentException("bank.security.jwt.secret must be at least 32 bytes for HS256");
        }
        this.signingKey = Keys.hmacShaKeyFor(bytes);
        this.issuer = issuer;
        this.audience = audience;
        this.ttlSeconds = ttlSeconds;
    }

    public IssuedToken issue(AppUser user) {
        Instant now = Instant.now();
        Instant expiresAt = now.plusSeconds(ttlSeconds);

        var builder = Jwts.builder()
                .subject(user.getUsername())
                .issuer(issuer)
                .audience().add(audience)
                .and()
                .id(UUID.randomUUID().toString())
                .issuedAt(Date.from(now))
                .expiration(Date.from(expiresAt))
                .claim(SecurityClaims.USER_ID, user.getId().toString())
                .claim(SecurityClaims.FULL_NAME, user.getFullName())
                .claim(SecurityClaims.ROLES, List.of(user.getRole().name()));

        if (user.getCustomerId() != null) {
            builder.claim(SecurityClaims.CUSTOMER_ID, user.getCustomerId().toString());
        }

        String token = builder.signWith(signingKey, Jwts.SIG.HS256).compact();
        return new IssuedToken(token, expiresAt);
    }

    public long getTtlSeconds() {
        return ttlSeconds;
    }

    public record IssuedToken(String token, Instant expiresAt) {
    }
}
