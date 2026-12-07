# 3. API reference

All traffic goes through the API gateway at `http://localhost:8080` (Compose) or
`http://localhost:4200` (Angular dev server, proxied). Services can also be called directly on 8081 and
8082, but each one validates the JWT itself, so a token is still required.

- Content type: `application/json`
- Auth: `Authorization: Bearer <accessToken>` on everything except `POST /api/auth/login`, actuator
  health and the OpenAPI/Swagger endpoints
- Time format: ISO-8601 UTC (`2026-01-31T10:15:30Z`)
- Pagination: `?page=0&size=20`; `size` is clamped to 1–100, `page` to ≥ 0
- Correlation: send `X-Correlation-Id` or let the gateway generate one; it is echoed and logged

OpenAPI UI (direct service URLs): `/swagger-ui/index.html`, JSON at `/v3/api-docs`.

## 3.1 Error contract

Every handled error returns the same envelope (`ApiError`):

```json
{
  "timestamp": "2026-01-31T10:15:30.123Z",
  "status": 422,
  "error": "Unprocessable Entity",
  "code": "INSUFFICIENT_FUNDS",
  "message": "Account 1000000001 has insufficient funds",
  "path": "/api/transfers",
  "correlationId": "9f0c2d1e-…",
  "fieldErrors": [
    { "field": "amount", "message": "amount must be greater than zero" }
  ]
}
```

`fieldErrors` is present for bean-validation failures. Codes:

| Code | HTTP | Meaning |
| --- | --- | --- |
| `VALIDATION_FAILED` | 400 | request body/params failed validation |
| `INVALID_CREDENTIALS` | 401 | bad username or password |
| `UNAUTHENTICATED` | 401 | missing/expired/invalid token |
| `ACCESS_DENIED` | 403 | authenticated but role not allowed |
| `RESOURCE_NOT_FOUND` | 404 | unknown customer/account/transfer/payment |
| `DUPLICATE_RESOURCE` | 409 | duplicate email, account number, idempotency conflict |
| `ACCOUNT_NOT_ACTIVE` | 409 | frozen/closed account used for money movement |
| `INVALID_TRANSFER_STATE` | 409 | transition not allowed from the current state |
| `IDEMPOTENCY_CONFLICT` | 409 | same key reused with a different payload |
| `INSUFFICIENT_FUNDS` | 422 | withdrawal/debit exceeds balance |
| `CURRENCY_MISMATCH` | 422 | source/target/request currency differ |
| `LIMIT_EXCEEDED` | 422 | daily transfer limit exceeded |
| `PAYMENT_REJECTED` | 422 | clearing rejected the payment |
| `EXTERNAL_SERVICE_ERROR` | 502 | upstream returned an unusable response |
| `SERVICE_UNAVAILABLE` | 503 | dependency unavailable |
| `CIRCUIT_OPEN` | 503 | Resilience4j circuit is open |
| `INTERNAL_ERROR` | 500 | unexpected failure |

## 3.2 Authentication

### POST /api/auth/login — public

```json
{ "username": "teller1", "password": "Teller@123" }
```

`200 OK`:

```json
{
  "accessToken": "eyJhbGciOiJIUzI1NiJ9...",
  "tokenType": "Bearer",
  "expiresInSeconds": 3600,
  "username": "teller1",
  "fullName": "Priya Sharma",
  "roles": ["TELLER"],
  "customerId": null
}
```

`401 INVALID_CREDENTIALS` on failure. The token is HS256, issuer `bank-auth`, audience
`bank-frontoffice`, claims `sub`, `roles`, `fullName`, `customerId`, `iat`, `exp`.

### GET /api/auth/me

Returns `UserProfile` for the current token: `username`, `fullName`, `roles`, `customerId`.

## 3.3 Customers

| Method | Path | Roles | Description |
| --- | --- | --- | --- |
| GET | `/api/customers?query=&page=&size=` | any authenticated | search by name, number, email, phone |
| GET | `/api/customers/{id}` | any authenticated | one customer |
| POST | `/api/customers` | TELLER, MANAGER, ADMIN | create |
| PUT | `/api/customers/{id}` | TELLER, MANAGER, ADMIN | update |
| PATCH | `/api/customers/{id}/status?active=true\|false` | MANAGER, ADMIN | activate/deactivate |

`POST`/`PUT` body (`CustomerRequest`):

```json
{
  "firstName": "Diya",
  "lastName": "Nair",
  "email": "diya.nair@example.com",
  "phone": "+91 98765 43210",
  "nationalId": "AADHAAR-1234",
  "dateOfBirth": "1992-04-17",
  "addressLine": "12 Marine Drive, Mumbai"
}
```

Required: `firstName`, `lastName`, `email`, `phone`. `dateOfBirth` must be in the past.
`201 Created` with `Location: /api/customers/{id}` on create.

`CustomerResponse`: `id`, `customerNumber`, `fullName`, `firstName`, `lastName`, `email`, `phone`,
`nationalId`, `dateOfBirth`, `addressLine`, `status` (`ACTIVE`/`INACTIVE`), `createdAt`.

## 3.4 Accounts

| Method | Path | Roles | Description |
| --- | --- | --- | --- |
| GET | `/api/accounts?customerId=&page=&size=` | any authenticated | paged register |
| GET | `/api/accounts/{accountNumber}` | any authenticated | one account |
| POST | `/api/accounts` | TELLER, MANAGER, ADMIN | open account |
| POST | `/api/accounts/{accountNumber}/deposit` | TELLER, MANAGER, ADMIN | cash deposit |
| POST | `/api/accounts/{accountNumber}/withdraw` | TELLER, MANAGER, ADMIN | cash withdrawal |
| GET | `/api/accounts/{accountNumber}/transactions?page=&size=` | any authenticated | ledger, newest first |
| PATCH | `/api/accounts/{accountNumber}/status?status=ACTIVE\|FROZEN\|CLOSED` | MANAGER, ADMIN | lifecycle |

Open account (`OpenAccountRequest`):

```json
{
  "customerId": "0d0f8f56-9b34-4a5e-9c9a-9d3f7f0b1a2c",
  "accountType": "SAVINGS",
  "currency": "INR",
  "openingDeposit": 5000.00,
  "dailyTransferLimit": 50000.00
}
```

`currency` defaults to the bank default when omitted. `201 Created` with the account and a
`Location` header. Account numbers are generated with the bank prefix (e.g. `1000000005`).

Money movement (`MoneyMovementRequest`):

```json
{ "amount": 250.00, "description": "Branch counter deposit" }
```

Returns the updated `AccountResponse`. `amount` must be > 0 with at most 2 decimals. A withdrawal that
exceeds the balance → `422 INSUFFICIENT_FUNDS`; frozen/closed account → `409 ACCOUNT_NOT_ACTIVE`.

`AccountResponse`: `id`, `accountNumber`, `customerId`, `customerName`, `accountType`, `status`,
`currency`, `balance`, `dailyTransferLimit`, `openedAt`.

`TransactionResponse`: `id`, `type` (`DEPOSIT`, `WITHDRAWAL`, `TRANSFER_DEBIT`, `TRANSFER_CREDIT`,
`REVERSAL_CREDIT`), `amount` (negative for debits), `balanceAfter`, `reference`, `description`, `transferId`,
`createdAt`.

Account status transitions: `ACTIVE → FROZEN → ACTIVE`, `ACTIVE|FROZEN → CLOSED` (terminal).
Closing requires a zero balance; move funds out first.

## 3.5 Transfers

| Method | Path | Roles | Description |
| --- | --- | --- | --- |
| POST | `/api/transfers` | TELLER, MANAGER, ADMIN | initiate, requires `Idempotency-Key` |
| GET | `/api/transfers/{id}` | any authenticated | current SAGA state |
| GET | `/api/transfers?status=&accountNumber=&page=&size=` | any authenticated | search, newest first |
| GET | `/api/transfers/{id}/payment` | any authenticated | live payment view (degradable) |

Create (`CreateTransferRequest`):

```json
{
  "sourceAccountNumber": "1000000001",
  "targetAccountNumber": "1000000002",
  "targetBankCode": "BANK001",
  "beneficiaryName": "Diya Nair",
  "amount": 250.00,
  "currency": "INR",
  "description": "Monthly rent"
}
```

Headers: `Idempotency-Key: <uuid>`. If the header is omitted the server still works, but a retry can
duplicate the transfer; the SPA always sends one.

`201 Created` + `Location: /api/transfers/{id}`. The returned status is immediately `DEBITED`: the
source account has been debited and the `FUNDS_DEBITED` event is in the outbox. Settlement happens
asynchronously; poll `GET /api/transfers/{id}` (or the payment view) until it is terminal.

Validation: 10–20 digit account numbers, 3–11 uppercase alphanumeric bank code, beneficiary 2–140
chars, amount > 0 with ≤ 2 decimals, 3-letter uppercase currency. Business checks: both accounts must
be `ACTIVE` with the requested currency, the amount must not exceed the source account's per-transfer
limit (`dailyTransferLimit`), the source balance must cover the amount, and source and target must not
be the same account when the target bank is `BANK001`.

Same-bank transfers credit the target in account-service when clearing succeeds; transfers to another
bank code are settled by the external house only.

`TransferResponse`:

```json
{
  "id": "uuid",
  "reference": "TRF12345678AB",
  "sourceAccountNumber": "1000000001",
  "targetAccountNumber": "1000000002",
  "targetBankCode": "BANK001",
  "beneficiaryName": "Diya Nair",
  "amount": 250.00,
  "currency": "INR",
  "description": "Monthly rent",
  "status": "COMPLETED",
  "failureReason": null,
  "paymentId": "uuid",
  "externalReference": "CLR-…",
  "createdAt": "2026-01-31T10:15:30Z",
  "updatedAt": "2026-01-31T10:15:33Z",
  "completedAt": "2026-01-31T10:15:33Z"
}
```

Statuses: `INITIATED` (transient), `DEBITED`, `COMPLETED`, `COMPENSATING`, `COMPENSATED`, `FAILED`.
`FAILED` is reserved for a transfer that could not even be debited/started; clearing failures end as
`COMPENSATED`.

Payment view (`GET /api/transfers/{id}/payment`):

```json
{
  "payment": {
    "paymentId": "uuid",
    "transferId": "uuid",
    "status": "SUCCESS",
    "externalReference": "CLR-1F2E3D",
    "failureReason": null,
    "attempts": 1,
    "updatedAt": "2026-01-31T10:15:33Z"
  },
  "available": true,
  "message": null
}
```

When payment-service is down or the circuit is open: `available: false`, `payment: null`, and a
human-readable `message`; HTTP status stays `200`. When no payment exists yet: `available: true`,
`payment: null`, message "No payment record yet for this transfer".

## 3.6 Payments

| Method | Path | Roles | Description |
| --- | --- | --- | --- |
| GET | `/api/payments?status=&page=&size=` | any authenticated | payment journal |
| GET | `/api/payments/{id}` | any authenticated | one payment |
| GET | `/api/payments/by-transfer/{transferId}` | any authenticated | payment of a transfer |
| GET | `/api/payments/stats` | any authenticated | aggregate counts |

`PaymentResponse`: `id`, `transferId`, `transferReference`, `sourceAccountNumber`,
`targetAccountNumber`, `targetBankCode`, `beneficiaryName`, `amount`, `currency`, `status`, `attempts`,
`nextAttemptAt`, `externalReference`, `failureReason`, `createdAt`, `updatedAt`, `processedAt`.

Statuses: `PENDING` (queued or waiting for a retry), `PROCESSING` (an attempt is running),
`SUCCESS`, `FAILED` (business rejection or attempts exhausted).

Stats:

```json
{ "total": 12, "pending": 1, "processing": 0, "success": 9, "failed": 2 }
```

## 3.7 External clearing simulator

Base URL `http://localhost:8090/api/v1/clearing`; no JWT (it represents a third party).

### POST /payments

Header `Idempotency-Key` (required). Body:

```json
{
  "paymentReference": "PAY-…",
  "sourceAccountNumber": "1000000001",
  "targetAccountNumber": "1000000002",
  "targetBankCode": "BANK001",
  "beneficiaryName": "Diya Nair",
  "amount": 250.00,
  "currency": "INR"
}
```

`200 OK`:

```json
{ "clearingReference": "CLR-A1B2C3D4", "status": "ACCEPTED", "reason": null }
```

Deterministic behaviour:

| Condition | Result |
| --- | --- |
| target account ends with `0000` | `422`, reason `BENEFICIARY_ACCOUNT_INVALID` |
| amount has more than 2 decimals | `422`, reason `AMOUNT_SCALE_INVALID` |
| beneficiary contains `TIMEOUT` (case-insensitive) | sleeps, then `504` |
| random draw < `clearing.failure-rate` | `503` |
| otherwise | `200 ACCEPTED` |
| same `Idempotency-Key` replayed | original decision (including rejections) |

### GET /stats → `{ "decisions": 42, "failureRate": 0.0 }`

### POST /chaos?failureRate=0.5 → changes the transient failure probability

### POST /reset → `204`, forgets idempotency decisions (useful between demos)

## 3.8 Actuator

All four Spring apps expose `health,info,metrics,prometheus`:

- `/actuator/health`, `/actuator/health/readiness`, `/actuator/health/liveness`
- `/actuator/circuitbreakers` (account/payment), `/actuator/circuitbreakerevents`
- health details require an authenticated MANAGER/ADMIN token (`show-details: when_authorized`)

## 3.9 curl walkthrough

```bash
TOKEN=$(curl -s -X POST http://localhost:8080/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"teller1","password":"Teller@123"}' | jq -r .accessToken)

curl -s http://localhost:8080/api/accounts?page=0\&size=5 -H "Authorization: Bearer $TOKEN" | jq

curl -s -X POST http://localhost:8080/api/transfers \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -H "Idempotency-Key: $(uuidgen)" \
  -d '{"sourceAccountNumber":"1000000001","targetAccountNumber":"1000000002","targetBankCode":"BANK001","beneficiaryName":"Diya Nair","amount":250.00,"currency":"INR","description":"rent"}' | jq
```
