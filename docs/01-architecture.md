# 1. Architecture

## 1.1 Goals and scope

The MVP models the front-office of a retail bank: a teller manages customers and accounts, moves money
in and out, and initiates transfers to accounts at this bank or at another bank. Outgoing transfers need
an external clearing house, which can fail — so the system must never leave a customer debited without
either settling the transfer or crediting the money back.

Non-functional goals that shaped the design:

- **Two independently deployable business services**, each owning its database schema.
- **Asynchronous, event-driven collaboration** (Kafka) rather than distributed transactions.
- **Explicit compensation** for partial failures (SAGA).
- **Graceful degradation** when a dependency is slow or down (Resilience4j).
- **A realistic security boundary** (JWT at the edge and in each service).
- **Tests that run anywhere**, without a Docker daemon (H2, embedded Kafka, WireMock).

## 1.2 Services and responsibilities

### bank-common (library)

Shared contract only, no Spring beans and no persistence:

- `api` — `ApiError`, `FieldErrorDetail`, `LoginRequest/Response`, `PageResponse<T>`, `UserProfile`.
- `enums` — `AccountStatus`, `AccountType`, `CustomerStatus`, `EventType`, `PaymentStatus`,
  `TransactionType`, `TransferStatus`, `UserRole`.
- `error` — `ErrorCode`, `BankException` and typed subclasses (`NotFoundException`, `ConflictException`,
  `ValidationException`, `InsufficientFundsException`, `ExternalServiceException`, …).
- `events` — `SagaEvent` plus `FundsDebitedEvent`, `PaymentCompletedEvent`, `PaymentFailedEvent`,
  `TransferStatusChangedEvent`.
- `messaging` — `KafkaTopics` (topic and header names) and `SecurityClaims` constants.

Both services depend on this module, which is why the reactor build order matters (`bank-common` first)
and why the Dockerfile copies the whole reactor.

### account-service (8081) — system of record for money movement

Owns `bank_accounts`:

- customers, accounts, transactions, users (with BCrypt hashes)
- transfers (`Transfer` aggregate) and their state machine
- JWT issuing (`/api/auth/login`)
- SAGA **initiator** and **compensator**: debits the source, publishes `FUNDS_DEBITED`, consumes
  `PAYMENT_COMPLETED` / `PAYMENT_FAILED`
- outbox + inbox tables
- Feign client to payment-service for the read-only "payment view" endpoint

Key classes: `TransferService` (validation, debit, outbox write, transfer creation),
`TransferSagaService` (terminal and compensating transitions), `AccountSagaListener` (Kafka entry),
`OutboxPublisher` (polling relay), `PaymentQueryService` (Feign + circuit breaker).

### payment-service (8082) — clearing participant

Owns `bank_payments`:

- payments created from `FUNDS_DEBITED` events
- a state machine `PENDING → PROCESSING → SUCCESS | FAILED`
- retry scheduling with exponential backoff and stuck-payment recovery
- the Feign client to the external clearing house, wrapped in a circuit breaker and retry
- outbox + inbox tables
- read endpoints and aggregate statistics for the UI

Key classes: `FundsDebitedListener`, `PaymentCommandService` (idempotent creation), `PaymentProcessor`
(scheduled poller), `PaymentProcessingService` (one attempt), `ClearingGateway` (Resilience4j boundary),
`PaymentStateService` (guarded transitions).

### api-gateway (8080)

Spring Cloud Gateway (reactive). Responsibilities:

- single public entry point for the SPA and API clients
- JWT validation as an OAuth2 resource server
- path-based routing (account vs payment service)
- correlation id injection/propagation
- consistent JSON errors for authentication/authorization failures

It holds **no business logic** and no database.

### external-clearing-simulator (8090)

A deliberately small Spring Boot app that behaves like an external bank:

- accepts clearing requests, returns a clearing reference
- idempotent by `Idempotency-Key`
- deterministic rejection hooks and a configurable random failure rate
- runtime chaos/reset/stats endpoints for demos and tests

It is a test double, not a business service, which is why the project still has exactly two business
microservices.

### frontend (Angular 19)

Standalone components, signals, functional router guard and HTTP interceptor, lazy-loaded routes, one
global design system in `src/styles.css`. All calls are relative (`/api/...`); in development the CLI
proxy forwards them to the gateway, in containers nginx does.

Pages: login, dashboard (portfolio summary + recent activity), customers, accounts (ledger + cash
movements), transfers (SAGA timeline + compensation), payments (retries, clearing reference, stats).

## 1.3 Synchronous vs asynchronous collaboration

| Interaction | Style | Why |
| --- | --- | --- |
| SPA → gateway → service | HTTP/JSON | request/response UX, JWT auth |
| account-service → payment-service (payment view) | Feign (HTTP) | read-only query, must degrade gracefully |
| payment-service → clearing house | Feign (HTTP) | external protocol is HTTP |
| account-service ↔ payment-service (transfer flow) | Kafka events | decoupling, retries, no distributed transaction |

A transfer is **accepted** and debited synchronously, then settled asynchronously. The API therefore
returns `201` with `status = DEBITED`; the UI polls the transfer and the payment view.

## 1.4 Data ownership

Each service has its own schema and never reads the other's tables:

```
bank_accounts: customer, bank_account, account_transaction, transfer, app_user,
               outbox_event, processed_event
bank_payments: payment, outbox_event, processed_event
```

Cross-service data is replicated in the event payload (account numbers, beneficiary, amount), so
payment-service can operate without calling back. Payment ids/references flow back on completion
events. This is the standard "database per service" boundary; the cost is duplicated, eventually
consistent data, which is acceptable for a payment participant.

## 1.5 Why choreography and not orchestration

The SAGA is a **choreography**: there is no central orchestrator. account-service reacts to payment
outcomes and payment-service reacts to debit events.

- Fewer moving parts and no single point of failure.
- Each service owns its transitions and compensations.
- The topic is the audit log of the flow.

The trade-off is that the overall flow is implicit in the event graph, so the state machine is
documented in [05-saga-and-transactions.md](05-saga-and-transactions.md) and mirrored in the UI's SAGA
timeline. For a much larger number of participants an orchestrator (e.g. Camunda or a dedicated
saga service) would become easier to reason about.

## 1.6 No service registry

Feign and gateway targets are plain configurable URLs (`PAYMENT_SERVICE_URL`, `ACCOUNT_SERVICE_URL`).
Eureka was intentionally left out: it adds a server, client dependencies and startup ordering to a
six-process demo without changing the architectural lessons. In Docker Compose and Kubernetes, DNS
already provides stable names (`payment-service:8082`, `account-service:8081`); in a real platform the
same properties would point at a load balancer or a service mesh.

## 1.7 Request flow: list accounts

```
SPA GET /api/accounts?page=0&size=10  (Authorization: Bearer …)
  → api-gateway: validate JWT, add X-Correlation-Id, route
  → account-service: JWT validated again, correlation id copied to MDC,
    AccountService queries MySQL with a pageable, maps to PageResponse<AccountResponse>
  ← 200 {content, page, size, totalElements, totalPages}
```

## 1.8 Failure flow: clearing rejects a payment

```
transfer COMPLETED? no.
account-service   debit source, transfer=DEBITED, outbox FUNDS_DEBITED       [local TX]
outbox publisher  → Kafka bank.saga.events
payment-service   inbox dedupe, payment=PENDING, commit                       [local TX]
payment processor payment=PROCESSING → Feign clearing → 422 rejection
                  payment=FAILED, outbox PAYMENT_FAILED                       [local TX]
outbox publisher  → Kafka bank.saga.events
account-service   inbox dedupe; transfer DEBITED → COMPENSATING;
                  credit source, transfer=COMPENSATED, outbox TRANSFER_COMPENSATED [local TX]
UI                shows COMPENSATED and the reason
```

At no point do two services share a transaction. Every step is locally atomic; the SAGA guarantees
that a failed later step triggers an earlier step's inverse.

## 1.9 Deployment topology

- **Local dev**: JVMs on the host, MySQL/Kafka optionally in Docker, Angular dev server with proxy.
- **Docker Compose**: one container per component plus MySQL and Kafka; nginx serves the SPA and proxies
  `/api` to the gateway.
- **Kubernetes**: namespace, ConfigMap/Secret, MySQL StatefulSet, Kafka StatefulSet, Deployments for the
  four apps, Services, an Ingress. See [10-kubernetes.md](10-kubernetes.md).

Health endpoints (`/actuator/health/readiness`, `/actuator/health/liveness`) are used by both Compose
and Kubernetes probes.

## 1.10 Deliberate simplifications

| Simplification | Consequence / next step |
| --- | --- |
| Transfer accepted before settlement | UI must poll; a real bank would show `PENDING` |
| No Eureka / config server | URLs via env vars; use platform DNS or a mesh |
| Single Kafka broker, replication factor 1 | Demo only; production needs ≥3 brokers |
| Same-bank credit applied on completion, not atomically with debit | Acceptable for MVP; document limits |
| JWT secret shared symmetrically | Use an identity provider with RS256/JWKS in production |
| Daily limit checked at initiation only | Concurrent transfers could exceed it; a reservation ledger would fix it |
| No rate limiting / WAF at the gateway | Add at the ingress or API management layer |
| Payment lookup degrades to `available=false` | The UI shows a warning instead of failing the page |
