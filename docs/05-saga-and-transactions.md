# 5. SAGA and transactions

## 5.1 Why a SAGA

A transfer touches two services and an external clearing house. A single ACID transaction across them
is not an option: the clearing house is a third party on HTTP, and each service owns its own database.
The project therefore uses the **SAGA pattern in choreography form**, with explicit compensating
transactions.

- **Local transaction** = one service, one database, atomic.
- **SAGA** = a sequence of local transactions connected by events; if a later step fails, earlier steps
  are undone by compensations.
- **At-least-once delivery** (Kafka) + **idempotent consumers** (inbox) + **transactional outbox**.

## 5.2 Participants and messages

| Step | Actor | Local transaction | Emits |
| --- | --- | --- | --- |
| 1 | account-service | debit source, ledger entry, transfer=`DEBITED`, outbox row | `FUNDS_DEBITED` |
| 2 | payment-service | inbox insert, payment=`PENDING` | – |
| 3 | payment-service | payment=`PROCESSING` → clearing → `SUCCESS`/`FAILED`, inbox/outbox | `PAYMENT_COMPLETED` / `PAYMENT_FAILED` |
| 4a | account-service | inbox insert, credit internal target, transfer=`COMPLETED`, outbox | `TRANSFER_COMPLETED` |
| 4b | account-service | inbox insert, transfer=`COMPENSATING` → credit source, ledger reversal, transfer=`COMPENSATED`, outbox | `TRANSFER_COMPENSATED` |

Topic: `bank.saga.events` (3 partitions, keyed by `transferId`, so all events of one transfer are
ordered on one partition). Dead letter topic: `bank.saga.events.dlt`.

Every message is a JSON string with headers:

| Header | Example | Purpose |
| --- | --- | --- |
| `eventType` | `FUNDS_DEBITED` | routing/deserialization without polymorphic JSON |
| `eventId` | UUID | inbox deduplication |
| `correlationId` | UUID | log correlation and tracing across services |

The consumer reads the header first and then deserializes the payload into the concrete record.
Unknown event types are ignored, which allows additive evolution.

### Event payloads

```json
// FUNDS_DEBITED
{
  "eventId": "…", "transferId": "…",
  "sourceAccountNumber": "1000000001",
  "targetAccountNumber": "1000000002",
  "targetBankCode": "BANK001",
  "beneficiaryName": "Diya Nair",
  "amount": 250.00, "currency": "INR",
  "transferReference": "TRF12345678AB",
  "occurredAt": "2026-01-31T10:15:30Z"
}
```

```json
// PAYMENT_COMPLETED
{
  "eventId": "…", "transferId": "…", "paymentId": "…",
  "externalReference": "CLR-A1B2C3D4",
  "amount": 250.00, "currency": "INR",
  "occurredAt": "2026-01-31T10:15:33Z"
}
```

```json
// PAYMENT_FAILED
{
  "eventId": "…", "transferId": "…", "paymentId": "…",
  "amount": 250.00, "currency": "INR",
  "reason": "Beneficiary account is invalid",
  "retryable": false,
  "occurredAt": "2026-01-31T10:15:33Z"
}
```

`TRANSFER_COMPLETED` / `TRANSFER_COMPENSATED` are published for audit/notifications and are not
consumed by the MVP flow.

## 5.3 State machines

### Transfer (account-service)

```
                 initiate
                    │
              ┌─────▼─────┐
              │ INITIATED │  (persisted inside the transaction)
              └─────┬─────┘
             debit ok│debit fails
        ┌───────────▼──┐   ┌────────┐
        │   DEBITED    │   │ FAILED │
        └──┬────────┬──┘   └────────┘
 PAYMENT_  │        │ PAYMENT_FAILED
 COMPLETED │        ▼
        ┌──▼───────┐ ┌─────────────┐
        │COMPLETED │ │COMPENSATING │
        └──────────┘ └──────┬──────┘
                            │ credit source
                       ┌────▼───────┐
                       │COMPENSATED │
                       └────────────┘
```

Transitions are guarded in the aggregate (`Transfer.markDebited`, `markCompleted`,
`markCompensating`, `markCompensated`, `markFailed`) and the entity is selected with
`SELECT … FOR UPDATE`, so duplicate or out-of-order events cannot corrupt the state.

### Payment (payment-service)

```
create ─▶ PENDING ──claim──▶ PROCESSING ──clearing ok──▶ SUCCESS
             ▲                    │
             │                    ├─ business rejection ─▶ FAILED
             └── retry scheduled ─┴─ transient failure ───┘ (attempts < max)
                                  └─ attempts exhausted ──▶ FAILED
```

`PENDING.nextAttemptAt` drives retries. A `PROCESSING` payment older than
`bank.payments.stuck-timeout-minutes` (5) is reset by `recoverStuckPayments()` so a crash mid-call
does not strand money.

## 5.4 Sequence — success

```
SPA            account-service          Kafka              payment-service        clearing
 │ POST /transfers   │                    │                      │                   │
 ├──────────────────▶│ debit + outbox     │                      │                   │
 │◀──201 DEBITED─────┤ commit             │                      │                   │
 │                   ├─ outbox poll ─────▶ FUNDS_DEBITED          │                   │
 │                   │                    ├─────────────────────▶│ inbox + PENDING   │
 │                   │                    │                      ├── POST payment ──▶│
 │                   │                    │                      │◀── 200 ACCEPTED ──┤
 │                   │                    │  PAYMENT_COMPLETED   │ outbox            │
 │                   │◀───────────────────┼──────────────────────┤                   │
 │                   │ credit target,     │                      │                   │
 │                   │ COMPLETED + outbox │                      │                   │
 │ GET /transfers/id │                    │                      │                   │
 ├──────────────────▶│ COMPLETED          │                      │                   │
 │◀──────────────────┤                    │                      │                   │
```

The source is already debited when the API returns; only the credit to the target and the final
status wait for clearing. For an external target (`targetBankCode != BANK001`), account-service does
not credit anything — the external house settles it.

## 5.5 Sequence — compensation

```
account-service                      Kafka                 payment-service        clearing
 debit, DEBITED ──FUNDS_DEBITED──────▶                        PENDING
                                                             PROCESSING
                                                             POST payment ────────▶ 422 / 503×retries
                                                             FAILED
 COMPENSATING ◀──PAYMENT_FAILED───────                        PAYMENT_FAILED
 credit source, REVERSAL_CREDIT
 COMPENSATED
```

`handlePaymentFailed` is **status-guarded**: it acts only for a transfer in `DEBITED`. If the transfer
is already `COMPLETED`, `COMPENSATED` or `FAILED` the event is marked processed and ignored. This is
essential because Kafka may redeliver and because a late `PAYMENT_FAILED` could otherwise reverse a
completed transfer.

## 5.6 Idempotency, at three levels

1. **HTTP** — `Idempotency-Key` on `POST /api/transfers`, stored in `transfer.idempotency_key` with a
   unique index. Repeating a request returns the original transfer; it never debits twice.
   (The MVP returns the existing transfer regardless of payload; a stricter version would compare the
   payload and return `409 IDEMPOTENCY_CONFLICT`. The error code exists for that extension.)
2. **Producer** — the **transactional outbox**. The domain change and the event row commit together.
   A scheduled publisher sends unpublished rows oldest-first, then sets `published_at`. If the
   process dies after sending but before marking, the row is sent again — an acceptable duplicate.
3. **Consumer** — the **inbox**. `processed_event.event_id` is the primary key. The listener checks
   `existsById` and inserts the id in the same transaction as the business change. A duplicate event
   hits the primary key or the existence check and produces no second credit/debit.

The clearing call is idempotent by `Idempotency-Key` (payment id + attempt-independent reference), so a
retry after a timeout cannot double-settle at the external house.

## 5.7 Retries and dead letters

| Layer | Policy |
| --- | --- |
| HTTP create | no automatic retry; the client resends with the same idempotency key |
| Kafka outbox publisher | every 2 s, retries until published, records `attempts`/`last_error` |
| Kafka listener | Spring `DefaultErrorHandler` with fixed backoff, then publish to `bank.saga.events.dlt` |
| Clearing call | Resilience4j Retry, 2 attempts, 300 ms apart, only for `ClearingUnavailableException` |
| Payment document | up to `PAYMENT_MAX_ATTEMPTS` (3) attempts with exponential backoff from 2 s (2 s, 4 s, 8 s) |
| Stuck `PROCESSING` | recovered after 5 minutes and retried |

Malformed payloads are wrapped in `IllegalArgumentException` and go directly to the DLT (not retried).
Business rejections (`ClearingRejectedException`, HTTP 4xx) are never retried and never open the
circuit breaker; they are a valid, deterministic outcome.

## 5.8 Transaction boundaries in code

```java
// account-service: one transaction for debit + transfer + event
@Transactional
public TransferResponse initiate(CreateTransferRequest request, String key) {
    Transfer existing = transferRepository.findByIdempotencyKey(key).orElse(null);
    if (existing != null) return TransferResponse.from(existing);
    BankAccount source = accountRepository.findByAccountNumberForUpdate(...);
    source.ensureActive(); source.ensureCurrency(...); source.ensureWithinTransferLimit(...);
    Transfer transfer = transferRepository.save(new Transfer(...));
    source.debit(request.amount());
    transactionRepository.save(new AccountTransaction(..., TRANSFER_DEBIT, ...));
    transfer.markDebited();
    outboxService.append(transfer.getId(), new FundsDebitedEvent(...));
    return TransferResponse.from(transfer);
}
```

```java
// payment-service: claim outside the HTTP call, record outcome atomically
Optional<Payment> claimed = stateService.claim(paymentId);      // PENDING -> PROCESSING
ClearingResponse response = gateway.submit(payment);            // no DB transaction open
stateService.markSuccess(payment.getId(), response.clearingReference());
// markSuccess: payment=SUCCESS + outbox PAYMENT_COMPLETED + inbox row in one transaction
```

Calling the clearing house outside a database transaction avoids holding row locks for the duration of
a network call.

## 5.9 Outbox and inbox tables

Both services have identical `outbox_event` / `processed_event` tables (see
[04-database.md](04-database.md)). The publisher is a `@Scheduled` component controlled by
`bank.outbox.publisher-enabled`; tests disable it to avoid background noise and call the publisher
directly.

```java
@Scheduled(fixedDelayString = "${bank.outbox.poll-interval-ms:2000}")
public void publishPending() {
    List<OutboxEvent> batch = repository.findTop50ByPublishedAtIsNullOrderByCreatedAtAsc();
    for (OutboxEvent event : batch) {
        kafkaTemplate.send(topic, key, payload) // headers eventType/eventId/correlationId
            .get(sendTimeout);
        event.markPublished();
    }
}
```

## 5.10 Failure matrix

| Failure point | Effect | Recovery |
| --- | --- | --- |
| debit fails (balance, status, limit) | no transfer, `4xx` | caller fixes input |
| API crashes after commit, before response | transfer exists and proceeds | client retries with the same idempotency key |
| Kafka down | transfer stays `DEBITED`, outbox grows | publisher retries; broker reconnect |
| duplicate `FUNDS_DEBITED` | second copy ignored by inbox | – |
| payment-service down during debit | no impact; event stays in topic | consumed when it restarts |
| clearing 503/timeout | payment retried up to 3 attempts | then `PAYMENT_FAILED` → compensation |
| clearing 422 | immediate permanent failure | compensation |
| account-service down during compensation | event stays on the topic; consumer offset not committed | redelivered on restart |
| source frozen before compensation | credit still succeeds (credits ignore status) | transfer `COMPENSATED` |
| duplicate `PAYMENT_COMPLETED` after `FAILED` | ignored, state guard | – |
| poison message | retries then DLT | inspect `bank.saga.events.dlt`, replay manually |

## 5.11 Operational visibility

- `transfer` and `payment` expose the whole timeline through the API and the UI.
- Every log line carries `[correlationId]` (MDC) from the gateway header or the Kafka header.
- `outbox_event.attempts`/`last_error` show stuck publishers.
- `processed_event` lets you audit which events a service applied.
- `/actuator/prometheus` exposes `resilience4j_circuitbreaker_*` and Kafka client metrics.
- Dead letters: `kafka-console-consumer --topic bank.saga.events.dlt`.

## 5.12 Known limits

- The target credit is applied when clearing succeeds, not at debit time; a long-running clearing
  window means the target sees the money later. The UI shows `DEBITED` in the meantime.
- Kafka transactions are not used across outbox and topic; at-least-once plus inbox is the chosen
  guarantee.
- There is no automatic replay tool for the DLT (manual by design in the MVP).
- Transfer compensation emits `TRANSFER_COMPENSATED` even when the state changes `COMPENSATING →
  COMPENSATED` inside one transaction; consumers only see the terminal event.
