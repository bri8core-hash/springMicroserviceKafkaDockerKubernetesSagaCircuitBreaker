# 6. Resilience

The system assumes dependencies will fail: the external clearing house can reject or time out, the
payment-service can be down when the transfer detail screen asks for status, Kafka can be unavailable at
startup, and transient network errors will happen. Resilience is layered so a failure becomes a
controlled outcome (retry, compensation, degraded response) rather than an inconsistent ledger.

## 6.1 Circuit breakers (Resilience4j)

### payment-service → external clearing (`clearingService`)

Configured in `payment-service/src/main/resources/application.yml`:

```yaml
resilience4j:
  circuitbreaker:
    instances:
      clearingService:
        slidingWindowType: COUNT_BASED
        slidingWindowSize: 10
        minimumNumberOfCalls: 5
        failureRateThreshold: 50
        waitDurationInOpenState: 15s
        permittedNumberOfCallsInHalfOpenState: 2
        automaticTransitionFromOpenToHalfOpenEnabled: true
        registerHealthIndicator: true
        ignoreExceptions:
          - com.bank.frontoffice.payment.client.ClearingRejectedException
```

- **Opens** when ≥50% of the last 10 calls fail (and at least 5 calls were observed).
- **Half-open** after 15s, allowing 2 probe calls.
- **Business rejections are ignored** (`ClearingRejectedException`, HTTP 4xx from clearing). A rejected
  payment is a correct decision, not a flaky dependency; counting it would open the breaker and block
  healthy traffic.
- Technical failures (`ClearingUnavailableException`, 5xx/timeout/IO) count as failures.

The breaker wraps `ClearingGateway.submit(...)` (`@CircuitBreaker(name="clearingService")`). When open,
the call fails fast with `CallNotPermittedException`; `PaymentProcessingService` treats it as a
transient failure, records the reason, schedules the next attempt, and eventually emits
`PAYMENT_FAILED` when attempts are exhausted — which triggers SAGA compensation. So a dead clearing
house never leaves a transfer stuck in `DEBITED` forever.

### account-service → payment-service query (`paymentQuery`)

```yaml
resilience4j:
  circuitbreaker:
    instances:
      paymentQuery:
        slidingWindowType: COUNT_BASED
        slidingWindowSize: 10
        minimumNumberOfCalls: 5
        failureRateThreshold: 50
        waitDurationInOpenState: 10s
        permittedNumberOfCallsInHalfOpenState: 2
        automaticTransitionFromOpenToHalfOpenEnabled: true
        registerHealthIndicator: true
```

`PaymentQueryService.lookup` is annotated with `@CircuitBreaker(name="paymentQuery", fallbackMethod="fallback")`.
The fallback returns:

```json
{ "payment": null, "available": false, "message": "Payment service is temporarily unavailable" }
```

This is a **read-only enrichment** for the transfer detail screen. The SAGA never depends on it. The
UI renders a warning instead of failing the whole page.

### Thread-pool bulkhead (account-service)

```yaml
resilience4j:
  thread-pool-bulkhead:
    instances:
      paymentQuery:
        coreThreadPoolSize: 2
        maxThreadPoolSize: 4
        queueCapacity: 16
```

The payment lookup is isolated so a slow payment-service cannot consume the account-service request
threads. (The Feign call is synchronous in the current code path; the bulkhead configuration is in place
for the annotated boundary and keeps the dependency budget explicit.)

## 6.2 Retries

### Clearing HTTP retry (Resilience4j)

```yaml
resilience4j:
  retry:
    instances:
      clearingService:
        maxAttempts: 2
        waitDuration: 300ms
        retryExceptions:
          - com.bank.frontoffice.payment.client.ClearingUnavailableException
        ignoreExceptions:
          - com.bank.frontoffice.payment.client.ClearingRejectedException
```

Only transient clearing failures are retried, and only within one processing attempt. The retry is
narrow (2 attempts, 300 ms) to avoid holding the processing slot; longer backoff is handled at the
payment-document level.

### Payment-level retry (state machine)

`PaymentStateService.handleTransientFailure`:

- if `attempts < maxAttempts` (default 3): status becomes `PENDING`, `nextAttemptAt = now + backoff * 2^(attempts-1)`.
- if attempts are exhausted: status becomes `FAILED`, a `PAYMENT_FAILED` event is written to the outbox.

Defaults: `bank.payments.max-attempts=3`, `bank.payments.retry-backoff-seconds=2`.
Backoff sequence: 2s, 4s, 8s (capped by attempts). All values are configurable.

### Outbox publisher

Unpublished outbox rows are polled every 2 seconds and retried indefinitely until Kafka accepts them.
Each attempt increments `attempts` and records `last_error`, which makes stuck events visible in the DB.

### Kafka consumer

`DefaultErrorHandler` with a fixed backoff (1s, 3 attempts) for retryable handler exceptions, then the
record is published to `bank.saga.events.dlt` by `DeadLetterPublishingRecoverer`. Deserialization errors
and malformed payloads are not retried (`IllegalArgumentException` thrown by the listener).

## 6.3 Timeouts

| Boundary | Value | Where |
| --- | --- | --- |
| Feign connect/read (account→payment) | 2000 / 3000 ms | `spring.cloud.openfeign.client.config.payment-service` |
| Feign connect/read (payment→clearing) | 2000 / 2500 ms | `spring.cloud.openfeign.client.config.clearing-service` |
| Kafka producer request/delivery | 5000 / 15000 ms | `spring.kafka.producer.properties` |
| Outbox Kafka send `.get()` | 5000 ms | `bank.outbox.send-timeout-ms` |
| DB connection checkout | 5000 ms | Hikari `connection-timeout` |
| Stuck `PROCESSING` payment | 5 minutes | `bank.payments.stuck-timeout-minutes` |
| HTTP server shutdown | graceful, 20s phase | `spring.lifecycle.timeout-per-shutdown-phase` |

The clearing Feign read timeout (2.5s) is shorter than the simulator's artificial `TIMEOUT` delay
(~3.5s), so a "slow clearing" becomes a transient failure, is retried, then compensated — which is the
behaviour the demo relies on.

## 6.4 Idempotency as resilience

Retries are safe because every side effect is idempotent:

- transfer create: `idempotency_key` unique constraint;
- SAGA consumer: `processed_event` PK insert + status guard;
- payment creation: unique `transfer_id` + inbox row;
- clearing call: `Idempotency-Key` header (transfer reference) so the simulator returns the original
  decision on replay;
- compensation: only `DEBITED → COMPENSATING → COMPENSATED`, and a duplicate `PAYMENT_FAILED` is ignored.

## 6.5 Graceful degradation

| Failure | What the user sees |
| --- | --- |
| payment-service down during transfer detail lookup | transfer still loads; payment panel shows "Payment service is temporarily unavailable" |
| clearing down | payment becomes `PENDING`/retrying, then `FAILED`; transfer becomes `COMPENSATED`; balance restored |
| Kafka temporarily down at startup | app starts (`admin.fail-fast=false`), publisher keeps retrying outbox |
| Kafka record malformed | logged, routed to DLT, consumer continues |
| gateway cannot reach a backend | gateway returns JSON `503`/`504` via `GlobalGatewayErrorWebExceptionHandler`-style status mapping |

The transfer detail endpoint deliberately catches the Feign/CB failure and converts it into
`PaymentQueryResult.unavailable(...)` with HTTP 200 — the contract is "best-effort enrichment".

## 6.6 Health and observability

Actuator exposes:

- `/actuator/health`, `/actuator/health/liveness`, `/actuator/health/readiness`
- `/actuator/metrics`, `/actuator/prometheus`
- circuit breaker state is included in health (`management.health.circuitbreakers.enabled=true`)

Log pattern includes the correlation id: `%5p [%X{correlationId:-no-correlation}]`. The same
correlation id is propagated HTTP→HTTP (`X-Correlation-Id` filter) and Kafka header→MDC.

## 6.7 What is not covered (and would be next)

- Rate limiting / bulkheading at the gateway (add Redis rate limiter or ingress limits).
- Client-side load balancing / service discovery.
- Kafka producer transactions / exactly-once semantics (outbox+inbox chosen instead).
- Distributed tracing export (OpenTelemetry agent would fit; correlation id is the manual hook).
- Persistent retry/DLQ operator tooling.
- Per-user/per-account request quotas.

The current choices are sized for a demonstrable, locally runnable MVP: every failure mode above can be
exercised with the clearing simulator's chaos endpoints and by stopping a container.
