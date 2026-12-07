package com.bank.frontoffice.account.service;

import com.bank.frontoffice.account.domain.AppUser;
import com.bank.frontoffice.common.enums.UserRole;
import com.bank.frontoffice.common.security.SecurityClaims;
import io.jsonwebtoken.Claims;
import io.jsonwebtoken.Jwts;
import io.jsonwebtoken.security.Keys;
import org.junit.jupiter.api.Test;

import javax.crypto.SecretKey;
import java.nio.charset.StandardCharsets;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

class JwtTokenServiceTest {

    private static final String SECRET = "unit-test-secret-unit-test-secret-0123456789";

    @Test
    void issuesTokenWithRolesAndIssuer() {
        JwtTokenService service = new JwtTokenService(SECRET, "bank-auth", "bank-frontoffice", 3600);
        AppUser user = new AppUser("teller1", "hash", "Priya Sharma", UserRole.TELLER, null);

        JwtTokenService.IssuedToken issued = service.issue(user);

        SecretKey key = Keys.hmacShaKeyFor(SECRET.getBytes(StandardCharsets.UTF_8));
        Claims claims = Jwts.parser().verifyWith(key).build()
                .parseSignedClaims(issued.token()).getPayload();

        assertThat(claims.getSubject()).isEqualTo("teller1");
        assertThat(claims.getIssuer()).isEqualTo("bank-auth");
        assertThat(claims.getAudience()).contains("bank-frontoffice");
        assertThat(claims.get(SecurityClaims.ROLES, List.class)).containsExactly("TELLER");
        assertThat(claims.getExpiration()).isAfter(claims.getIssuedAt());
        assertThat(claims.getId()).isNotBlank();
    }

    @Test
    void rejectsShortSecret() {
        assertThatThrownBy(() -> new JwtTokenService("too-short", "bank-auth", "bank", 60))
                .isInstanceOf(IllegalArgumentException.class)
                .hasMessageContaining("32 bytes");
    }
}
