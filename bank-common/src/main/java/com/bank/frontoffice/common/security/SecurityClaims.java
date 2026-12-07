package com.bank.frontoffice.common.security;

/**
 * Claim names shared by the token issuer (account-service) and every token consumer
 * (gateway, account-service, payment-service).
 */
public final class SecurityClaims {

    public static final String ISSUER = "bank-auth";
    public static final String AUDIENCE = "bank-frontoffice";
    public static final String ROLES = "roles";
    public static final String USER_ID = "uid";
    public static final String FULL_NAME = "name";
    public static final String CUSTOMER_ID = "customerId";
    public static final String ROLE_PREFIX = "ROLE_";

    public static final String HEADER_CORRELATION_ID = "X-Correlation-Id";
    public static final String HEADER_USER = "X-User";
    public static final String HEADER_ROLES = "X-Roles";

    private SecurityClaims() {
    }
}
