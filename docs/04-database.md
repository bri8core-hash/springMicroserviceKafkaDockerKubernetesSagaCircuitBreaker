# 4. Database design

Two MySQL 8 schemas, one per business service. **Flyway is the schema owner**; Hibernate runs with
`ddl-auto: none`. Migrations live in `src/main/resources/db/migration` (`V1__init.sql`) and are applied
on startup with `baseline-on-migrate: true`.

```
bank_accounts  ── account-service
bank_payments  ── payment-service
```

The schemas never join across databases; cross-service state travels in Kafka events. The
`infra/mysql/init/01-databases.sql` script only creates the databases and the `bankuser` account.

Conventions:

- `id` is a `CHAR(36)` UUID generated in Java (`UUID.randomUUID()`). All UUID columns, including
  foreign keys, are annotated/mapped as `CHAR` (`hibernate.type.preferred_uuid_jdbc_type: CHAR`):
  Hibernate 6 otherwise binds them as `BINARY(16)` on MySQL and inserts fail with
  `Incorrect string value`.
- Money is `DECIMAL(19,2)` and mapped to `BigDecimal`; never floating point.
- Timestamps are `DATETIME(6)` in UTC (`hibernate.jdbc.time_zone=UTC`, connections use `serverTimezone=UTC`).
- Every mutable entity has `version BIGINT` for JPA optimistic locking, plus `created_at`/`updated_at`
  from `BaseEntity`.
- Enum values are stored as strings (`VARCHAR`), so the data stays readable and migrations are simple.
- Charset `utf8mb4` everywhere.

## 4.1 bank_accounts

### customer

| Column | Type | Notes |
| --- | --- | --- |
| id | CHAR(36) PK | |
| customer_number | VARCHAR(20) | unique, generated (`CUS-…`) |
| first_name, last_name | VARCHAR(80) | |
| email | VARCHAR(160) | unique |
| phone | VARCHAR(20) | |
| national_id | VARCHAR(30) | nullable |
| date_of_birth | DATE | nullable |
| address_line | VARCHAR(255) | nullable |
| status | VARCHAR(20) | `ACTIVE`, `INACTIVE` |
| created_at, updated_at, version | | |

Indexes: `uk_customer_number`, `uk_customer_email`, `ix_customer_last_name`.

### bank_account

| Column | Type | Notes |
| --- | --- | --- |
| id | CHAR(36) PK | |
| account_number | VARCHAR(20) | unique, generated with the bank prefix |
| customer_id | CHAR(36) FK → customer | |
| account_type | VARCHAR(20) | `SAVINGS`, `CURRENT` |
| status | VARCHAR(20) | `ACTIVE`, `FROZEN`, `CLOSED` |
| currency | VARCHAR(3) | ISO code, e.g. `INR` |
| balance | DECIMAL(19,2) | authoritative balance |
| daily_transfer_limit | DECIMAL(19,2) | checked at transfer initiation |
| created_at, updated_at, version | | `openedAt` maps to `created_at` |

Indexes: `uk_account_number`, `ix_account_customer`. The FK prevents orphan accounts.

### account_transaction (append-only ledger)

| Column | Type | Notes |
| --- | --- | --- |
| id | CHAR(36) PK | |
| account_id | CHAR(36) FK → bank_account | |
| account_number | VARCHAR(20) | denormalised for querying |
| txn_type | VARCHAR(30) | `DEPOSIT`, `WITHDRAWAL`, `TRANSFER_DEBIT`, `TRANSFER_CREDIT`, `REVERSAL_CREDIT` |
| amount | DECIMAL(19,2) | signed: negative for debits |
| balance_after | DECIMAL(19,2) | snapshot for statements |
| reference | VARCHAR(40) | human-readable reference |
| description | VARCHAR(255) | nullable |
| transfer_id | CHAR(36) | nullable, links to the transfer |
| created_at, updated_at, version | | |

Indexes: `ix_txn_account (account_number, created_at)` for statements, `ix_txn_transfer` for
per-transfer drill-down. Rows are inserted, never updated by business code.

### transfer (SAGA state)

| Column | Type | Notes |
| --- | --- | --- |
| id | CHAR(36) PK | |
| reference | VARCHAR(40) | unique, `TRF-yyyyMMdd-XXXXXX` |
| source_account_id | CHAR(36) | owning account id |
| source_account_number | VARCHAR(20) | denormalised |
| target_account_number | VARCHAR(20) | |
| target_bank_code | VARCHAR(11) | |
| beneficiary_name | VARCHAR(140) | |
| amount | DECIMAL(19,2) | |
| currency | VARCHAR(3) | |
| description | VARCHAR(255) | nullable |
| status | VARCHAR(20) | `INITIATED`…`FAILED` |
| failure_reason | VARCHAR(255) | set on compensation/failure |
| payment_id | CHAR(36) | filled from `PAYMENT_COMPLETED` |
| external_reference | VARCHAR(80) | clearing reference |
| idempotency_key | VARCHAR(80) | unique, from the HTTP header |
| completed_at | DATETIME(6) | terminal timestamp |
| created_at, updated_at, version | | |

Indexes: `uk_transfer_reference`, `uk_transfer_idempotency`, `ix_transfer_source`,
`ix_transfer_status`, `ix_transfer_created`.

The unique idempotency key is the backbone of safe retries: a repeated POST with the same key returns
the original transfer (or a conflict if the payload differs). MySQL allows multiple `NULL`s in a unique
index, so transfers created without the header are still accepted.

### outbox_event

| Column | Type | Notes |
| --- | --- | --- |
| id | CHAR(36) PK | also the event id used in Kafka |
| aggregate_id | CHAR(36) | transfer id |
| event_type | VARCHAR(40) | `FUNDS_DEBITED`, `TRANSFER_COMPLETED`, `TRANSFER_COMPENSATED` |
| payload | TEXT | serialized JSON event |
| published_at | DATETIME(6) | null until sent |
| attempts | INT | send attempts |
| last_error | VARCHAR(500) | last failure message |
| created_at, updated_at, version | | |

Index `ix_outbox_pending (published_at, created_at)` supports the "oldest unpublished first" query.
Rows are written in the same transaction as the domain change, then published by a poller.

### processed_event (inbox)

| Column | Type | Notes |
| --- | --- | --- |
| event_id | CHAR(36) PK | id of the consumed event |
| consumer | VARCHAR(60) | consumer name (`account-service`) |
| processed_at | DATETIME(6) | |

Inserting the event id is the deduplication step: a duplicate key means the event was already handled,
so the listener returns without side effects. The row and the business change commit together.

### app_user

| Column | Type | Notes |
| --- | --- | --- |
| id | CHAR(36) PK | |
| username | VARCHAR(80) | unique |
| password_hash | VARCHAR(100) | BCrypt |
| full_name | VARCHAR(120) | claim in the JWT |
| role | VARCHAR(20) | `TELLER`, `MANAGER`, `ADMIN` |
| customer_id | CHAR(36) | nullable, links a portal user to a customer |
| enabled | BIT(1) | |
| last_login_at | DATETIME(6) | updated on successful login |
| created_at, updated_at, version | | |

## 4.2 bank_payments

### payment

| Column | Type | Notes |
| --- | --- | --- |
| id | CHAR(36) PK | |
| transfer_id | CHAR(36) | unique — exactly one payment per transfer |
| transfer_reference | VARCHAR(40) | snapshot for display |
| source_account_number | VARCHAR(20) | |
| target_account_number | VARCHAR(20) | |
| target_bank_code | VARCHAR(11) | |
| beneficiary_name | VARCHAR(140) | |
| amount | DECIMAL(19,2) | |
| currency | VARCHAR(3) | |
| status | VARCHAR(20) | `PENDING`, `PROCESSING`, `SUCCESS`, `FAILED` |
| attempts | INT | incremented per clearing attempt |
| next_attempt_at | DATETIME(6) | retry schedule, null when no retry pending |
| external_reference | VARCHAR(80) | clearing reference |
| failure_reason | VARCHAR(255) | last/business reason |
| processed_at | DATETIME(6) | when it became terminal |
| created_at, updated_at, version | | |

Indexes: `uk_payment_transfer` (idempotent creation), `ix_payment_status`,
`ix_payment_due (status, next_attempt_at)` for the processor's due query.

### outbox_event / processed_event

Same shape as in `bank_accounts`. payment-service publishes `PAYMENT_COMPLETED` and `PAYMENT_FAILED`.

## 4.3 Transactions and consistency

Every business operation is one local transaction:

```java
@Transactional
public TransferResponse initiate(...) {
    // 1. lock/read account, check status, limit and balance
    // 2. account.balance -= amount
    // 3. insert account_transaction (TRANSFER_DEBIT)
    // 4. insert transfer (DEBITED)
    // 5. outboxService.append(transferId, new FundsDebitedEvent(...))
    // commit — all five steps or none
}
```

The publisher runs after commit (scheduled poller reading unpublished rows), which gives
**at-least-once** delivery. Consumers combine the inbox insert with their business change in one
transaction, giving **effectively-once** processing.

Concurrency: `@Version` on `BankAccount`, `Transfer`, `Payment` plus repository `findBy…ForUpdate`
(where used) prevent lost updates. A transfer debits with a conditional check on status
(`ACTIVE`) and sufficient balance inside the same transaction.

## 4.4 Query patterns

- Account register: `findAll(Specification, Pageable)` filtered by `customerId`, sorted by `createdAt DESC`.
- Customer search: case-insensitive `LIKE` over first/last name, customer number, email, phone.
- Ledger: by `accountNumber`, newest first, pageable.
- Transfer search: optional `status` and `sourceAccountNumber`/`targetAccountNumber`, newest first.
- Payments: optional `status`, newest first; stats via `countByStatus`.
- Due payments: `status = PENDING and nextAttemptAt <= now` (derived query), plus a stuck
  `PROCESSING` query using `updatedAt < now - 5 minutes`.

## 4.5 Migrations and evolution

Rules:

1. Never edit an applied migration; add `V2__description.sql`.
2. Keep changes backward compatible for one release (expand/contract) when services run side by side.
3. In production use a dedicated migration user, not the application user.
4. Back up before migrating; Flyway's history table is `flyway_schema_history`.

Reset a local environment:

```sql
DROP DATABASE bank_accounts;
DROP DATABASE bank_payments;
-- then re-run infra/mysql/init/01-databases.sql and restart the services
```

## 4.6 H2 compatibility

Tests use H2 in MySQL mode (`MODE=MySQL;DATABASE_TO_LOWER=TRUE`) with Flyway disabled and
`ddl-auto: create-drop`. MySQL-specific SQL is intentionally avoided in migrations and queries so the
same mappings work on H2. See [08-testing.md](08-testing.md).
