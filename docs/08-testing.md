# 8. Testing

## 8.1 Strategy

The tests are deliberately split by cost:

| Layer | Tool | What it proves | Needs |
| --- | --- | --- | --- |
| Domain unit tests | JUnit 5 + AssertJ | invariants, rounding, state guards | nothing |
| Service unit tests | Mockito | orchestration, idempotency branches, compensation | nothing |
| HTTP integration tests | `@SpringBootTest(RANDOM_PORT)` + H2 | validation, security, error contract, JSON shape | nothing |
| External-service integration | WireMock | clearing success/4xx/5xx + circuit breaker | nothing |
| Gateway integration | MockWebServer + Nimbus | routing, auth, header forwarding | nothing |
| Frontend unit tests | Karma + Jasmine + ChromeHeadless | auth storage, error formatting | Chrome |
| End-to-end | `scripts/smoke-test.ps1` | full SAGA through Kafka and MySQL | the running stack |

No test needs Docker, Testcontainers, a Kafka broker or a MySQL server. That is a conscious trade-off:
it makes `mvn verify` reproducible on a laptop, but it means Kafka wiring itself is only exercised by
the end-to-end smoke test (see 8.7).

## 8.2 Commands

```bash
# all backend unit + integration tests + coverage reports
mvn -B verify

# only fast unit tests
mvn -B test

# one module
mvn -B -pl account-service -am test
mvn -B -pl payment-service -am verify

# one test class (failsafe uses -Dit.test for *IT)
mvn -B -pl payment-service -am -Dit.test=PaymentClearingIT \
  -Dsurefire.failIfNoSpecifiedTests=false -Dfailsafe.failIfNoSpecifiedTests=false verify

# frontend
cd frontend
npm test          # ng test --watch=false --browsers=ChromeHeadless
npm run build     # production build, also type-checks templates
```

Surefire picks up `*Test`; failsafe picks up `*IT` (wired in the root `pom.xml`). JaCoCo writes HTML
and XML reports to `<module>/target/site/jacoco/` during `verify`.

## 8.3 Unit tests

### account-service — 23 tests

| Class | Tests | Focus |
| --- | --- | --- |
| `BankAccountTest` | 7 | debit/credit rounding (HALF_EVEN), insufficient funds, status and transfer-limit guards, credit allowed on a frozen account |
| `TransferTest` | 5 | legal/illegal state transitions, terminal states, reference/amount handling |
| `JwtTokenServiceTest` | 2 | issued token parses with the right issuer/roles, short secrets are rejected |
| `TransferServiceTest` | 4 | idempotent create, debit + ledger + outbox in one flow, insufficient funds leaves no transfer/event, same-account rejection |
| `TransferSagaServiceTest` | 5 | `PAYMENT_COMPLETED` credits internal target, external target is not credited, `PAYMENT_FAILED` compensates, duplicate event ignored, late failure after completion ignored |

### payment-service — 20 tests

| Class | Tests | Focus |
| --- | --- | --- |
| `PaymentTest` | 8 | state machine (`PENDING → PROCESSING → SUCCESS/FAILED`), attempt counting, backoff timestamp, illegal transitions |
| `PaymentStateServiceTest` | 7 | claim semantics, success writes outbox, permanent failure, transient retry, exhaustion, stuck `PROCESSING` recovery |
| `PaymentProcessingServiceTest` | 5 | success path, business rejection, transient failure, claim loss, one failure does not abort the batch |

Unit tests mock repositories (and the clearing gateway where appropriate), so they are fast (seconds)
and deterministic.

## 8.4 account-service HTTP integration test

`AccountApiIT` boots the real application on a random port with:

- H2 in MySQL mode, `ddl-auto: create-drop`, Flyway disabled;
- Kafka listeners disabled and the outbox publisher disabled (no broker);
- the real JWT filter chain, validation, exception handler and Flyway-independent schema.

Five scenarios:

1. unauthenticated `GET /api/accounts` → `401`, shared `ApiError`, correlation id present;
2. login with a seeded user → token + `TELLER` role;
3. wrong password → `401 INVALID_CREDENTIALS` (body parsed with the JDK HTTP client to avoid
   `HttpURLConnection`'s streaming-401 quirk);
4. create customer → open account → deposit → transfer, asserting `201`, `DEBITED`, the ledger row and
   an outbox `FUNDS_DEBITED` row;
5. invalid transfer payload → `400 VALIDATION_FAILED` with field errors.

The test uses `TestRestTemplate` deliberately: it exercises the same HTTP stack a client would.

## 8.5 payment-service clearing integration test (external service mocked)

`PaymentClearingIT` starts a **WireMock** server on a dynamic port and injects it as
`clients.clearing.url`. Everything else is real: the Feign client, the error decoder, the Resilience4j
retry/circuit breaker, the state service, H2 and the outbox table.

| Test | Stub | Assertion |
| --- | --- | --- |
| `fundsDebitedCreatesPendingPaymentIdempotently` | – | one payment per transfer even on redelivery |
| `acceptedClearingMarksPaymentSuccessfulAndEmitsCompletedEvent` | `200 ACCEPTED` | `SUCCESS`, external ref stored, `PAYMENT_COMPLETED` outbox, `Idempotency-Key` = payment id |
| `businessRejectionFailsPaymentImmediatelyAndEmitsFailedEvent` | `422` | `FAILED` immediately, `PAYMENT_FAILED` outbox, no retry |
| `transientClearingFailureSchedulesRetry` | `503` | back to `PENDING`, attempt counted, `nextAttemptAt` set, no failure event |
| `circuitBreakerOpensAfterRepeatedClearingFailuresAndFailsFast` | `503` | breaker opens, next call fails fast with `ClearingUnavailableException` |

The business-rejection test is the regression test for a subtle bug: a generic Resilience4j fallback
used to translate `ClearingRejectedException` into `ClearingUnavailableException`, which turned a
deterministic rejection into a retry. The gateway now has a more specific fallback that rethrows the
rejection.

## 8.6 Gateway integration test

`GatewayRoutesIT` runs the real gateway with two `MockWebServer` instances standing in for
account-service and payment-service (`ACCOUNT_SERVICE_URL`, `PAYMENT_SERVICE_URL`), and signs real HS256
tokens with Nimbus.

- no token → `401` JSON error + correlation id;
- `POST /api/auth/login` is public and proxied to account-service;
- a valid token is forwarded, preserving `Authorization` and the supplied `X-Correlation-Id`;
- `/api/payments/**` goes to payment-service, not account-service;
- a token signed with another secret → `401`.

This covers the routing table and the authentication filter without starting backends.

## 8.7 What the tests deliberately do not cover

Kafka is not started in the test JVMs. The listeners are disabled with
`spring.kafka.listener.auto-startup=false`, the outbox publisher with
`bank.outbox.publisher-enabled=false`, and `KafkaAdmin` is given a 2-second operation timeout so the
missing broker only produces a warning instead of a 60-second stall. The SAGA *logic* is covered by
unit tests; the Kafka *plumbing* (serialization, headers, consumer groups, DLT) is covered by:

```bash
docker compose up -d --build
pwsh scripts/smoke-test.ps1
```

which performs login → transfer → poll status → read the payment view, plus the chaos endpoints for
rejection and timeout scenarios. That path was executed on the development machine: the happy path
ended `COMPLETED` / payment `SUCCESS`, and both the closed-beneficiary (`…0000`) and `TIMEOUT` hooks
ended `COMPENSATED` with the source balance restored (the `TIMEOUT` run exhausted 3 attempts before
the circuit breaker opened). Evidence is in
[02-local-setup.md §2.11](02-local-setup.md#211-verified-local-run).

If you want Kafka in CI, the natural next step is a
`@SpringBootTest` with `@EmbeddedKafka` (the `spring-kafka-test` dependency is already on the test
classpath) and `@DynamicPropertySource` pointing `spring.kafka.bootstrap-servers` at the embedded
broker.

## 8.8 Frontend tests

Karma/Jasmine, 8 specs:

- `auth.service.spec.ts` — unauthenticated start, token/profile/role persistence on login, clearing the
  session on logout;
- `format.spec.ts` — status→tone mapping, `ApiError` flattening (including field errors), connection
  error message, currency formatting, initials.

`karma.conf.js` points `CHROME_BIN` at the installed Chrome. Run with `npm test`; CI can use the same
headless command.

## 8.9 Reading the results

```text
account-service  Tests run: 23, Failures: 0, Errors: 0
account-service  AccountApiIT        Tests run: 5
payment-service  Tests run: 20, Failures: 0, Errors: 0
payment-service  PaymentClearingIT   Tests run: 5
api-gateway      GatewayRoutesIT     Tests run: 5
frontend         Executed 8 of 8    SUCCESS
```

Reports:

- surefire: `<module>/target/surefire-reports/`
- failsafe: `<module>/target/failsafe-reports/`
- coverage: `<module>/target/site/jacoco/index.html`
- frontend: `frontend/coverage/` (when `--code-coverage` is passed)

## 8.10 CI sketch

```yaml
# .github/workflows/ci.yml (illustrative)
jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-java@v4
        with: { distribution: temurin, java-version: '21', cache: maven }
      - run: mvn -B verify
      - uses: actions/upload-artifact@v4
        with: { name: coverage, path: '**/target/site/jacoco' }
  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 22, cache: npm, cache-dependency-path: frontend/package-lock.json }
      - run: npm ci
        working-directory: frontend
      - run: npm test
        working-directory: frontend
      - run: npm run build
        working-directory: frontend
```

Add a third job that runs `docker compose up -d --build` and `scripts/smoke-test.sh` if you want the
Kafka path gated in CI; it is slower but catches serialization/consumer-group regressions.
