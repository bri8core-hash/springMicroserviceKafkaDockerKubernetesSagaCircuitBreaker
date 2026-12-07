# Bank Front Office MVP

A runnable reference implementation of a bank branch front-office: customers, accounts, internal
transfers and outgoing payments. Two Spring Boot business microservices collaborate over **Kafka**
using a **SAGA choreography**, persist to **MySQL**, call each other and an external clearing house
over **Feign**, and are protected by **Resilience4j**. An **Angular 19** single-page app signs users
in with **JWT** and drives the whole flow.

```
Angular 19 SPA ──HTTP/JWT──▶ api-gateway :8080 ──▶ account-service :8081 ──▶ MySQL bank_accounts
                                     │                     │
                                     │                     └─ Kafka bank.saga.events (producer + consumer)
                                     │                     │
                                     └────────────────────▶ payment-service :8082 ──▶ MySQL bank_payments
                                                           │
                                                           └─Feign─▶ external-clearing-simulator :8090
```

## What is inside

| Module | Port | Responsibility |
| --- | --- | --- |
| `bank-common` | – | Shared DTOs, events, enums, error contract, Kafka topic names |
| `account-service` | 8081 | Customers, accounts, deposits/withdrawals, transfers, JWT issuing, SAGA debit/compensation |
| `payment-service` | 8082 | Payment participant: clearing call, retries, outbox, payment queries and statistics |
| `api-gateway` | 8080 | Spring Cloud Gateway, JWT validation, routing, correlation ids |
| `external-clearing-simulator` | 8090 | Fake external bank with deterministic rejection hooks and a chaos rate |
| `frontend` | 4200 dev / 80 container | Angular SPA with login, dashboard, customers, accounts, transfers, payments |

## Status

Everything in this repository was built and run on the development machine:

- `mvn -B verify` — **BUILD SUCCESS**: 43 unit tests, 15 integration tests, JaCoCo reports.
- `npm test` — 8/8 Karma specs; `npm run build` — production bundle OK.
- The full stack was started with local MySQL (XAMPP MariaDB), a local Kafka 3.9.1 KRaft broker and
  the four JVMs. The smoke test completed a transfer end to end (`COMPLETED`, payment `SUCCESS`) and
  both failure hooks ended in `COMPENSATED` with the source balance restored. See
  [docs/02-local-setup.md §2.11](docs/02-local-setup.md#211-verified-local-run).
- Docker/Kubernetes assets are present but were not executed here because the Docker engine was not
  running on the build machine; see [docs/09-docker.md](docs/09-docker.md).

## Requirements

- JDK 21 (Temurin), Maven 3.9+
- Node 22 + npm 10 (frontend only)
- Docker Desktop (MySQL, Kafka, containers) **or** local MySQL 8 + Kafka 3.9
- Ports 8080, 8081, 8082, 8090, 9092, 3306, 4200 free

The original development machine has the JDK, Maven, Node, Kafka and kubectl under
`E:\software\Java`, and MySQL in `E:\software\xampp`.

## Quick start — everything in Docker

```bash
cp .env.example .env          # Windows: copy .env.example .env
docker compose up --build -d
docker compose ps             # wait for health: healthy
```

Open <http://localhost:4200> and sign in with one of the seeded users:

| User | Password | Roles |
| --- | --- | --- |
| `teller1` | `Teller@123` | TELLER |
| `manager1` | `Manager@123` | MANAGER |
| `admin` | `Admin@123` | ADMIN |

The gateway is at <http://localhost:8080>, the clearing simulator at <http://localhost:8090>.

## Quick start — infrastructure in Docker, JVMs on the host

```bash
mvn -B clean package -DskipTests
# MySQL + Kafka + clearing only
docker compose up -d mysql kafka external-clearing-simulator
# three Spring Boot processes with the right env vars
pwsh scripts/run-local.ps1 -SkipInfra        # Windows (or: powershell -File scripts/run-local.ps1 -SkipInfra)
./scripts/run-local.sh                      # bash (also starts infra)
cd frontend && npm ci && npm start
```

Plain Maven alternative: start MySQL and Kafka yourself, then run
`mvn -pl account-service spring-boot:run`, `payment-service`, `api-gateway` in three terminals.

## The happy path and the compensation path

1. A teller submits a transfer. `account-service` debits the source account, writes an outbox row and
   returns `201` with status `DEBITED`.
2. The outbox publisher emits `FUNDS_DEBITED` on `bank.saga.events`.
3. `payment-service` consumes it idempotently, creates a payment, and asks the clearing simulator to
   settle it (Feign + circuit breaker + retry).
4. On success it emits `PAYMENT_COMPLETED`; `account-service` marks the transfer `COMPLETED` and credits
   an internal target account when the target is one of ours.
5. On a business rejection or exhausted retries it emits `PAYMENT_FAILED`; `account-service` moves the
   transfer to `COMPENSATING`, credits the source account back, and marks it `COMPENSATED`.

Force a compensation in the UI by sending to an account number that ends in `0000`, or by including
`TIMEOUT` in the beneficiary name (simulated clearing timeout → retries → failure).

## Build and test

```bash
mvn -B clean verify                  # unit + integration tests for all Java modules
cd frontend && npm ci && npm test    # Karma/Jasmine with headless Chrome
cd frontend && npm run build         # production bundle
pwsh scripts/build.ps1               # Java + frontend together (bash: scripts/build.sh)
```

Integration tests use H2, WireMock and MockWebServer — no Docker daemon, Kafka broker or MySQL server
is required. The Kafka choreography itself is exercised by the end-to-end smoke test. See
[docs/08-testing.md](docs/08-testing.md).

## Package a distributable zip

```bash
pwsh scripts/package.ps1          # -> ../bank-frontoffice-mvp.zip
./scripts/package.sh              # same on bash (needs tar + zip)
# excludes target/, node_modules/, .angular/, dist/, .git/, *.log
```

## Documentation

| Document | Contents |
| --- | --- |
| [01-architecture.md](docs/01-architecture.md) | Module boundaries, request flows, design trade-offs |
| [02-local-setup.md](docs/02-local-setup.md) | Software installation, MySQL/Kafka startup, env vars |
| [03-api-reference.md](docs/03-api-reference.md) | Every endpoint, payload, status code and error code |
| [04-database.md](docs/04-database.md) | Schemas, tables, indexes, outbox/inbox |
| [05-saga-and-transactions.md](docs/05-saga-and-transactions.md) | Choreography, states, idempotency, compensation |
| [06-resilience.md](docs/06-resilience.md) | Circuit breakers, retries, bulkheads, degradation |
| [07-security.md](docs/07-security.md) | JWT issuing/validation, roles, gateway rules, CORS |
| [08-testing.md](docs/08-testing.md) | Unit tests, HTTP integration tests, WireMock/MockWebServer, end-to-end smoke test |
| [09-docker.md](docs/09-docker.md) | Dockerfiles, compose topology, health checks, commands |
| [10-kubernetes.md](docs/10-kubernetes.md) | Manifests, kustomize, rollout and verification |
| [11-development-journal.md](docs/11-development-journal.md) | Step-by-step record of how the project was built |
| [12-troubleshooting.md](docs/12-troubleshooting.md) | Common failures and fixes |

## Configuration cheatsheet

| Variable | Default | Used by |
| --- | --- | --- |
| `JWT_SECRET` | dev secret (≥32 bytes) | account-service, gateway, payment-service |
| `DB_URL` / `DB_USERNAME` / `DB_PASSWORD` | `jdbc:mysql://localhost:3306/bank_accounts` / `bankuser` / `bankpass` | both services |
| `KAFKA_BOOTSTRAP_SERVERS` | `localhost:9092` | both services |
| `PAYMENT_SERVICE_URL` | `http://localhost:8082` | account-service |
| `CLEARING_SERVICE_URL` | `http://localhost:8090` | payment-service |
| `ACCOUNT_SERVICE_URL` | `http://localhost:8081` | gateway |
| `CLEARING_FAILURE_RATE` | `0.0` | clearing simulator |
| `SEED_DATA` / `SEED_DEMO_DATA` | `true` | account-service seed users and demo customers |
| `OUTBOX_PUBLISHER_ENABLED` | `true` | both services (disable in unit tests) |
| `PAYMENT_MAX_ATTEMPTS` / `PAYMENT_RETRY_BACKOFF_SECONDS` | `3` / `2` | payment-service |
| `CORS_ALLOWED_ORIGINS` | localhost origins | all HTTP services |

> The committed JWT secret, database passwords and Kubernetes secrets are demo values. Replace them
> before deploying anywhere shared.
