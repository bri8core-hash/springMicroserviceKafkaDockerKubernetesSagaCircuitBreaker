# 7. Security

## 7.1 Model in one paragraph

The SPA authenticates against `account-service` (`POST /api/auth/login`) and receives a short-lived
HS256 JWT. Every other call goes through `api-gateway`, which validates the token before proxying.
`account-service` and `payment-service` validate the same token again as OAuth2 resource servers, so a
misconfigured route or a direct port call cannot skip authorization. There is no server-side session:
the token is the session, which keeps the services stateless and horizontally scalable.

```
SPA ──login──▶ account-service ──issues HS256 JWT──▶ SPA stores token
SPA ──Authorization: Bearer …──▶ gateway ──validates──▶ service ──validates again──▶ controller
```

## 7.2 Token contents

Issued by `JwtTokenService` (`account-service`):

| Claim | Example | Used for |
| --- | --- | --- |
| `sub` | `teller1` | username, shown in `/api/auth/me` |
| `iss` | `bank-auth` | validated by every decoder |
| `aud` | `bank-frontoffice` | audience (informational in this MVP) |
| `jti` | UUID | unique token id (supports future revocation lists) |
| `iat` / `exp` | now / now + 3600s | lifetime |
| `uid` | user UUID | stable identity independent of username |
| `name` | `Priya Sharma` | display name |
| `roles` | `["TELLER"]` | mapped to `ROLE_TELLER` authorities |
| `customerId` | UUID or absent | reserved for a future customer-facing portal |

The secret comes from `JWT_SECRET` (`bank.security.jwt.secret`). The application refuses to start with
a secret shorter than 32 bytes because HS256 requires a 256-bit key. The development default is
committed for convenience; **override it everywhere else**:

```bash
export JWT_SECRET="$(openssl rand -base64 48)"
```

All four JVMs must share the same secret and issuer. There is no key rotation endpoint; rotating means
deploying a new secret and accepting that existing tokens become invalid (which is also a blunt but
effective revocation mechanism).

## 7.3 Password storage

- Passwords are hashed with BCrypt (strength 10) in `DataSeeder`; only the hash is stored in
  `app_user.password_hash`.
- `POST /api/auth/login` uses `PasswordEncoder.matches`, so the plaintext never touches the database
  or logs.
- Failed logins return the same `401 INVALID_CREDENTIALS` whether the user exists or not, to avoid
  username enumeration.
- There is no password-change endpoint, lockout, or MFA in the MVP.

Seeded accounts (development only):

| Username | Password | Role |
| --- | --- | --- |
| `teller1` | `Teller@123` | `TELLER` |
| `manager1` | `Manager@123` | `MANAGER` |
| `admin` | `Admin@123` | `ADMIN` |

## 7.4 Authorization rules

The gateway requires a valid token for everything except `POST /api/auth/login`, actuator health/info
and CORS preflight. Fine-grained rules are enforced in the controllers with `@PreAuthorize`:

| Endpoint | TELLER | MANAGER | ADMIN |
| --- | :-: | :-: | :-: |
| `POST /api/auth/login`, `GET /api/auth/me` | ✔ | ✔ | ✔ |
| `GET /api/customers`, `GET /api/customers/{id}` | ✔ | ✔ | ✔ |
| `POST /api/customers`, `PUT /api/customers/{id}` | ✔ | ✔ | ✔ |
| `PATCH /api/customers/{id}/status` | – | ✔ | ✔ |
| `GET /api/accounts`, `GET /api/accounts/{number}` | ✔ | ✔ | ✔ |
| `GET /api/accounts/{number}/transactions` | ✔ | ✔ | ✔ |
| `POST /api/accounts`, `.../deposit`, `.../withdraw` | ✔ | ✔ | ✔ |
| `PATCH /api/accounts/{number}/status` | – | ✔ | ✔ |
| `POST /api/transfers` | ✔ | ✔ | ✔ |
| `GET /api/transfers`, `GET /api/transfers/{id}`, `.../payment` | ✔ | ✔ | ✔ |
| `GET /api/payments/**` | ✔ | ✔ | ✔ |

Reads are open to every authenticated role because a teller needs the same ledger view as a manager.
Destructive/administrative operations (customer and account status changes) require `MANAGER` or
`ADMIN`. The SPA hides menu items the role cannot use, but that is cosmetic: the server is the only
authority.

A role is attached to the token at login. Revoking a role in the database does not change an already
issued token until it expires or the user logs in again.

## 7.5 Gateway enforcement and defence in depth

`api-gateway` is a reactive Spring Cloud Gateway with `@EnableWebFluxSecurity`:

- `oauth2ResourceServer().jwt()` validates signature, `exp`, `nbf` and `iss`.
- `JwtGrantedAuthoritiesConverter` reads the `roles` claim and prefixes it with `ROLE_`.
- Unauthenticated requests receive `401` with the shared `ApiError` body, not an HTML page.
- Authorized requests are proxied unchanged, preserving `Authorization` and `X-Correlation-Id`
  (generated if absent).

Both business services repeat the validation. This is deliberate: the gateway is an optimization and a
single public entry point, not the only line of defence. Calling `http://localhost:8081` directly with
no token is still rejected.

## 7.6 CORS

CORS is configured identically in the gateway and account-service
(`bank.cors.allowed-origins`, env `CORS_ALLOWED_ORIGINS`). Defaults allow the Angular dev server
(`http://localhost:4200`), the gateway (`http://localhost:8080`) and `http://localhost` (nginx on port
80). Allowed headers include `Authorization`, `Content-Type`, `X-Correlation-Id` and
`Idempotency-Key`; exposed headers are `X-Correlation-Id` and `Location`.

In production the frontend is served from the same origin as the API (nginx proxies `/api/`), so CORS
is not involved at all. Keep the allow-list narrow in any environment where it is.

## 7.7 Error contract for auth failures

```json
{
  "timestamp": "2026-01-31T10:15:30Z",
  "status": 401,
  "error": "Unauthorized",
  "code": "UNAUTHENTICATED",
  "message": "Authentication is required",
  "path": "/api/accounts",
  "correlationId": "5f1c…"
}
```

| Situation | Status | Code |
| --- | --- | --- |
| no/invalid/expired token | 401 | `UNAUTHENTICATED` |
| wrong username or password | 401 | `INVALID_CREDENTIALS` |
| valid token, missing role | 403 | `ACCESS_DENIED` |
| validation failure after auth | 400 | `VALIDATION_FAILED` |

`SecurityErrorWriter` (MVC) and `ReactiveSecurityErrorWriter` (gateway) render these bodies so the SPA
can show the same error component everywhere.

## 7.8 Verifying by hand

```bash
# 1. login
TOKEN=$(curl -s -X POST http://localhost:8080/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"teller1","password":"Teller@123"}' | jq -r .accessToken)

# 2. authorized
curl -s http://localhost:8080/api/accounts -H "Authorization: Bearer $TOKEN" | jq '.totalElements'

# 3. no token -> 401
curl -s -o /dev/null -w '%{http_code}\n' http://localhost:8080/api/accounts

# 4. teller cannot change account status -> 403
curl -s -X PATCH 'http://localhost:8080/api/accounts/1000000001/status?status=FROZEN' \
  -H "Authorization: Bearer $TOKEN" | jq '{status,code}'

# 5. manager can
TOKEN=$(curl -s -X POST http://localhost:8080/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"manager1","password":"Manager@123"}' | jq -r .accessToken)
curl -s -X PATCH 'http://localhost:8080/api/accounts/1000000001/status?status=ACTIVE' \
  -H "Authorization: Bearer $TOKEN" | jq '.status'
```

## 7.9 Known limitations / next steps

- HS256 with a shared secret is simple but means every service can mint tokens. A real deployment
  would use RS256/ES256 with a JWKS endpoint and a dedicated identity provider (Keycloak, Entra ID,
  Auth0).
- No refresh tokens: after 60 minutes the SPA redirects to login.
- No revocation list, MFA, password policy, account lockout or audit trail of logins.
- No TLS in the compose setup. Terminate TLS at the ingress/reverse proxy and set
  `X-Forwarded-Proto` correctly.
- Tokens live in `localStorage` (simple, works across tabs). An httpOnly cookie + CSRF protection is
  the safer alternative for a public deployment.
- Actuator endpoints are only protected by the network in this MVP; expose them internally and keep
  `management.endpoints.web.exposure.include` minimal in production.
