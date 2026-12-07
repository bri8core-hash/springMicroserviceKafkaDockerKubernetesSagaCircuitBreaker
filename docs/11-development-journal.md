# 11. Development journal

A chronological record of how the MVP was built, including the decisions that were reversed and the
bugs that were found. It is written so that someone repeating the exercise knows where the sharp edges
are.

## 11.1 Environment setup

Nothing was installed globally except where unavoidable; everything lives under `E:\software\Java`:

| Tool | Version | Location |
| --- | --- | --- |
| JDK | Temurin 21.0.9 | `E:\software\Java\jdk-21` |
| Maven | 3.9.9 | `E:\software\maven` |
| Node.js / npm | 22.23.3 / 10.9.9 | `C:\Program Files\nodejs` |
| Kafka | 3.9.1 (Scala 2.13) | `E:\software\Java\kafka_2.13-3.9.1` |
| kubectl | 1.36.1 | on `PATH` |
| Docker Desktop | installed, engine not always running | `C:\Users\sandeep\AppData\Local\Programs\DockerDesktop` |
| MySQL (XAMPP / MariaDB) | 10.4.22, port 3306 | `E:\software\xampp\mysql` |
| Chrome | current | `C:\Program Files\Google\Chrome\Application\chrome.exe` |

The Kafka distribution is run directly from its `libs` directory rather than through the `.bat`
launchers: on this machine `kafka-storage.bat` fails with `The input line is too long`, a known
Windows `cmd` limitation when the classpath contains many jars. The equivalent Java invocation is:

```powershell
$k = 'E:\software\Java\kafka_2.13-3.9.1'
java -cp "$k\libs\*" kafka.tools.StorageTool random-uuid
java -cp "$k\libs\*" kafka.tools.StorageTool format -t <uuid> -c config\kraft\bfo-server.properties
java -cp "$k\libs\*" kafka.Kafka config\kraft\bfo-server.properties
```

`bfo-server.properties` is a copy of `config/kraft/server.properties` with `log.dirs` pointed at
`E:/software/Java/kafka-bfo-data`, `num.partitions=3` and `auto.create.topics.enable=true`. Running a
single-node KRaft broker avoids ZooKeeper and keeps the local run to one process.

## 11.2 Project skeleton

1. Created the parent `pom.xml` with `<packaging>pom</packaging>`, Java 21, Spring Boot 3.3.5 as the
   BOM, Spring Cloud 2023.0.3 for the gateway, and the module list.
2. Created `bank-common` with the pieces every service shares: `ApiError`, `PageResponse`, the
   `SecurityClaims` constants, the event DTO records and the `CorrelationIdFilter`.
3. Created the four applications from Spring Initializr-equivalent POMs, then removed anything not
   needed (no Eureka, no Config Server, no Sleuth — Micrometer tracing is used instead).

`bank-common` is a plain library, not a Spring Boot application: it has no `spring-boot-maven-plugin`
execution and is consumed as a normal jar.

## 11.3 Domain model first

The entities were written before the services so the invariants had a home:

- `BankAccount.debit/credit` use `BigDecimal` with `RoundingMode.HALF_EVEN` and `setScale(2)`, and
  throw `InsufficientFundsException` / `AccountNotActiveException`.
- `Transfer` is an explicit state machine; only the transitions in the table in
  [05-saga-and-transactions.md](05-saga-and-transactions.md) are legal.
- `Payment` is a second, smaller state machine for the clearing side.

Records are used for DTOs and Kafka events. Entities are plain classes with getters/setters — no
Lombok — so the mapping code is visible and the build has one less annotation processor.

## 11.4 Persistence decisions

- UUIDs are stored as `CHAR(36)`. `BINARY(16)` would be denser, but readable ids in SQL logs are worth
  more than the bytes in a reference project.
- Flyway owns the schema (`V1__init.sql` per service). Hibernate runs with
  `ddl-auto: validate` outside tests so drift fails fast.
- Every table that participates in messaging has an outbox; every consumer has a
  `processed_event` table for inbox dedupe. Both are written in the same transaction as the business
  change.

### The `Persistable` bug

Symptom: a newly created transfer stayed `INITIATED` in the database even though the in-memory object
was `DEBITED` and the debit had been applied.

Cause: `BaseEntity` used an assigned `UUID` id and implemented neither `Persistable` nor a version
field. Spring Data therefore treated the entity as *not new* whenever the id was non-null, called
`merge()` instead of `persist()`, and returned a managed copy. Subsequent mutations were applied to
the detached instance and silently discarded.

Fix: `BaseEntity` now implements `Persistable<UUID>` with a transient `isNew` flag set to `true` in
the constructor and cleared in `@PostLoad`/`@PostPersist`. This is a general fix for any entity with
an application-assigned identifier.

A related ordering bug was fixed at the same time: `TransferService` saved the transfer first and
debited the account afterwards, so a failed debit left a dangling transfer. It now debits first, then
saves the transfer and the outbox row.

### The UUID mapping bug (only visible on real MySQL)

The H2 integration tests passed while the very first local MySQL run failed during seeding with:

```text
Data truncation: Incorrect string value: '\xA9\x0FK\xAD\xB5\xA1...' for column `bank_account`.`customer_id`
```

Hibernate 6 maps `java.util.UUID` to `BINARY(16)` by default on MySQL, but the Flyway migrations use
`CHAR(36)`. H2 accepted the mismatch because H2 has a native UUID type, so the tests could not catch
it. The fix is one property in both services (main and test profiles):

```yaml
spring:
  jpa:
    properties:
      hibernate:
        type:
          preferred_uuid_jdbc_type: CHAR
```

`BaseEntity.id` additionally carries `@JdbcTypeCode(SqlTypes.CHAR)`. The lesson: an H2-based test
suite does not prove the production dialect mapping; the end-to-end run against real MySQL does.

Seeding was made row-by-row idempotent at the same time (`ensureCustomer`/`ensureAccount`): the first
version keyed demo data off `customerRepository.count() == 0`, so a failure between inserting customers
and inserting accounts left a database that could never finish seeding.


## 11.5 Security

The first attempt used a custom servlet filter that parsed the JWT itself. It was replaced with
Spring Security's OAuth2 resource server, because:

- the gateway is reactive and the services are servlet-based; the resource-server starter works in
  both;
- `JwtAuthenticationConverter` maps the `roles` claim to `ROLE_*` authorities without custom code;
- method security (`@PreAuthorize`) works out of the box.

The account-service issues tokens with Nimbus (`JwtTokenService`) using HS256. Every process shares
`JWT_SECRET`; the service refuses to start if the secret is shorter than 32 bytes, which catches the
classic "changeme" mistake early.

The gateway terminates authentication but does **not** replace the `Authorization` header: downstream
services validate the same token independently, so a compromised gateway is not a free pass.

## 11.6 SAGA

The first design used two topics (`bank.transfer.commands`, `bank.payment.events`). It was collapsed
into one `bank.saga.events` topic for the MVP because:

- both services already need to consume each other's events;
- ordering per transfer is preserved by the partition key (`transferId`);
- one topic with an `eventType` header is easier to demo and to inspect with a console consumer.

Compensation is implemented in `TransferSagaService` with **status guards**, not with "undo"
messages: `PAYMENT_FAILED` only credits back if the transfer is still `DEBITED`, and a late failure
after `COMPLETED` is ignored. That makes the handlers idempotent and safe under redelivery, which is
the property that actually matters in production.

## 11.7 Resilience4j

`ClearingGateway` wraps the Feign call with a circuit breaker and a retry. The retry is deliberately
narrow: it only matches `ClearingUnavailableException`, never `ClearingRejectedException`. A 422 from
the clearing house is a business answer and must not be retried.

A subtle bug was found by the integration test: the generic fallback method caught
`ClearingRejectedException` and rethrew it as `ClearingUnavailableException`, which turned an
immediate rejection into a retry and eventually a compensation with the wrong failure reason. The fix
is a specific fallback overload that rethrows the rejection unchanged:

```java
private ClearingResponse fallback(ClearingRequest request, ClearingRejectedException ex) {
    throw ex;
}

private ClearingResponse fallback(ClearingRequest request, Throwable ex) {
    throw new ClearingUnavailableException("Clearing house unavailable", ex);
}
```

The regression test `businessRejectionFailsPaymentImmediatelyAndEmitsFailedEvent` pins this down.

## 11.8 Gateway

Two gateway bugs were found only by running the full reactor:

1. `exchange.getRequest().mutate().headers(...)` threw `UnsupportedOperationException` because the
   request headers become read-only after the security filter chain. Fixed with a
   `ServerHttpRequestDecorator` that supplies a mutable copy.
2. The correlation filter was a gateway `GlobalFilter`, which runs *after* Spring Security. A 401
   therefore had no `X-Correlation-Id`. It was converted to an ordered `WebFilter`, which runs before
   security, and the gateway's `ServerHttpSecurity` now installs an explicit
   `authenticationEntryPoint`/`accessDeniedHandler`. Without the entry point, a malformed bearer token
   was answered by Spring's default `BearerTokenServerAuthenticationEntryPoint` with an empty body,
   while a missing token got the JSON error.

Both are documented as troubleshooting entries in [12-troubleshooting.md](12-troubleshooting.md).

## 11.9 Testing

Unit tests came with each service. Integration tests were added afterwards and drove several design
changes:

- **H2 instead of Testcontainers.** Docker was not reliable on the machine, so each IT boots the real
  application with H2 in MySQL mode, `ddl-auto: create-drop`, Flyway off, listeners off and the
  outbox publisher off. This tests HTTP, validation, security, JSON and JPA, but not real MySQL
  dialect details.
- **WireMock for the external clearing house.** The Feign client, error decoder, retry and circuit
  breaker are real; only the remote server is fake. Dynamic port injection via
  `@DynamicPropertySource` avoids port clashes.
- **MockWebServer for the gateway.** Two instances stand in for account-service and
  payment-service; Nimbus signs real tokens. This covers routing, header forwarding and the 401 shape
  without starting the backends.
- Test profiles set `spring.kafka.admin.operation-timeout: 2s` and `close-timeout: 1s`. Without them
  every context start waited ~30 s for KafkaAdmin to give up on a broker that is not there.

Test counts at the time of writing: 23 account unit, 20 payment unit, 5 `AccountApiIT`, 5
`PaymentClearingIT`, 5 `GatewayRoutesIT`, 8 frontend specs. All green.

`AccountApiIT` has one non-obvious detail: `TestRestTemplate` could not read a 401 body from a
streamed POST (`cannot retry due to server authentication, in streaming mode`), so that test uses the
JDK `HttpClient`; the rest use `TestRestTemplate`.

## 11.10 Frontend

Angular 19, standalone components, signals, functional guard and interceptor, lazy routes. Two
build-time lessons:

- pipes are lowercase: `| titlecase`, not `| titleCase`;
- `@else if (x; as y)` is rejected by the compiler; wrap it as `@else { @if (x; as y) { … } }`.

`npm install` needed `--fetch-retries=6 --fetch-retry-maxtimeout=60000` after repeated `ECONNRESET`.
`karma.conf.js` points `CHROME_BIN` at the installed Chrome so `npm test` works headless.

## 11.11 Packaging

The first full `mvn -B verify` failed only in `api-gateway` (5 tests, 500s caused by the read-only
header bug). After the decorator fix, 2 tests still failed because the correlation header was missing
on 401s. The `WebFilter` + explicit entry point fixed the remaining failures. The final reactor run
is green:

```text
account-service ............ SUCCESS [01:11 min]
payment-service ............ SUCCESS [01:02 min]
api-gateway ................ SUCCESS [32.588 s]
external-clearing-simulator  SUCCESS [0.382 s]
BUILD SUCCESS
```

## 11.12 Local end-to-end run

The stack was also started without Docker, because the Docker engine was not available:

- Kafka: single-node KRaft broker on `localhost:9092` (see 11.1);
- clearing simulator: `java -jar external-clearing-simulator-1.0.0.jar` on 8090;
- account-service on 8081, payment-service on 8082, gateway on 8080;
- database: the XAMPP MariaDB instance on 3306.

On that particular machine the bundled MariaDB's `mysql` system tables are damaged
(`ERROR 1034: Index for table 'db' is corrupt`), so `GRANT` fails and the `bankuser` account cannot be
granted schema privileges. The local run uses the `root` account with an empty password instead
(`--spring.datasource.username=root --spring.datasource.password=`). This is an environment problem,
not a project problem; the compose stack uses a clean MySQL 8.4 container and the `bankuser` grants
from `infra/mysql/init/01-databases.sql`.

MariaDB 10.4 is close enough to MySQL 8 for the schema in this project, but it is not the supported
target: the compose and Kubernetes manifests pin `mysql:8.4`.

## 11.13 What I would do next

1. Replace the disabled-Kafka integration tests with `@EmbeddedKafka` (or Testcontainers) in CI, so
   serialization and consumer groups are covered automatically rather than by the smoke test.
2. Add cumulative daily limits (a per-day aggregate table) instead of the per-transfer check.
3. Detect `Idempotency-Key` reuse with a different payload and return `409`.
4. Add a real settlement/reconciliation job for external transfers; today an external target is
   marked completed when the clearing house accepts it.
5. Introduce ShedLock or leader election if payment-service is scaled beyond one replica.
6. Replace the dev HS256 secret with an asymmetric key (RS256) and a JWKS endpoint, so services can
   validate tokens without sharing the signing secret.
