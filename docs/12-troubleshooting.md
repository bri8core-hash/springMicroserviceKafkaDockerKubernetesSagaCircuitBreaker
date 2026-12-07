# 12. Troubleshooting

Symptom → cause → fix. Start with the health endpoints and the logs; almost every problem in this
stack announces itself there.

```bash
curl -s http://localhost:8081/actuator/health | jq
curl -s http://localhost:8082/actuator/health | jq
curl -s http://localhost:8080/actuator/health | jq
docker compose ps
docker compose logs --tail=200 account-service payment-service api-gateway
```

## 12.1 Build and tooling

| Symptom | Cause | Fix |
| --- | --- | --- |
| `mvn` not found | Maven not on `PATH` | add `E:\software\maven\bin`, open a new shell |
| `release version 21 not supported` | Maven using an older JDK | `mvn -v`, set `JAVA_HOME=E:\software\Java\jdk-21` |
| compile error `record`/`sealed` | same as above | same |
| `Could not resolve dependencies` / timeouts | proxy/network | retry, or configure `~/.m2/settings.xml` mirror |
| `npm install` `ECONNRESET` | flaky registry connection | `npm install --fetch-retries=6 --fetch-retry-maxtimeout=60000`, then retry |
| Angular `NG8004: No pipe found with name 'titleCase'` | pipe names are lowercase | use `| titlecase` |
| Angular `"as" expression is only allowed on the primary @if block` | `@else if (x; as y)` is invalid | wrap the outer condition in `@else { @if (x; as y) { … } }` |
| Karma `ChromeHeadless` cannot start | Chrome not found | set `CHROME_BIN` in `frontend/karma.conf.js` to the installed Chrome |
| `ng test` hangs | watch mode | `npm test` uses `--watch=false` |
| Angular build OOM | Node heap | `NODE_OPTIONS=--max-old-space-size=4096 npm run build` |

## 12.2 Docker and compose

| Symptom | Cause | Fix |
| --- | --- | --- |
| `error during connect … dockerDesktopLinuxEngine` | Docker Desktop is not running | start `C:\Users\sandeep\AppData\Local\Programs\DockerDesktop\Docker Desktop.exe`, wait for “Engine running” |
| a service restarts with `Connection refused` to MySQL | MySQL not healthy yet | `docker compose ps`; wait for `healthy`; the app retries |
| `Access denied for user 'bankuser'` | volume initialised with different credentials, or init SQL never ran | `docker compose down -v` and recreate; check `infra/mysql/init/01-databases.sql` |
| `Table 'bank_accounts.flyway_schema_history' doesn't exist` | wrong DB/user or Flyway disabled | check `DB_URL`; Flyway must stay enabled outside tests |
| `Flyway validate failed: checksum mismatch` | a migration file was edited after it ran | add a new `V2__…sql` instead of editing V1, or reset the dev volume |
| Kafka clients keep logging `Connection to node -1 could not be established` | broker not up yet or wrong advertised listener | wait for healthy; inside compose use `kafka:9092`, from the host use `localhost:9092` |
| host cannot connect to Kafka while containers can | `KAFKA_ADVERTISED_LISTENERS` points at `kafka:9092` only | that is intentional for the compose network; run clients inside the network or add a host listener |
| port already in use (`bind: address already in use`) | another MySQL/Kafka/service on the port | change `MYSQL_PORT`/`GATEWAY_PORT`/… in `.env`, or stop the other process |
| images rebuild from scratch every time | source copy invalidates cache | expected after code changes; dependency layer is cached |
| `no space left on device` / slow builds | Docker disk usage | `docker system prune -a --volumes` (careful: removes unused volumes) |
| frontend shows 502 for `/api` | gateway not healthy | `docker compose logs api-gateway`; check `ACCOUNT_SERVICE_URL`/`PAYMENT_SERVICE_URL` |

## 12.3 Authentication and authorization

| Symptom | Cause | Fix |
| --- | --- | --- |
| every call returns `401 UNAUTHENTICATED` | missing/expired token, or gateway and service use different secrets | login again; ensure the same `JWT_SECRET` on all four JVMs |
| login works but the next call is `401` | token stored under a different key, or Authorization header not sent | check the Angular interceptor; `curl` with `-H "Authorization: Bearer $TOKEN"` |
| startup fails with `secret must be at least 32 bytes` | short `JWT_SECRET` | use ≥32 bytes (the default is 61) |
| `403 ACCESS_DENIED` on account/customer status change | teller role | use `manager1` or `admin` |
| `401` from `localhost:8081` but not through the gateway | direct call without the token | expected: services validate independently |
| browser CORS error | origin not in `CORS_ALLOWED_ORIGINS` | add the exact origin (scheme + host + port), restart gateway/account-service |
| `WWW-Authenticate: Bearer` with empty body | gateway was built before the resource-server entry point fix | rebuild `api-gateway`; a malformed token must return the shared JSON error |

## 12.4 Transfers and the SAGA

| Symptom | Cause | Fix |
| --- | --- | --- |
| transfer stays `DEBITED` forever | event not published, payment-service down, or consumer not subscribed | check outbox rows (`published_at is null`), payment-service logs, Kafka topic/consumer group |
| transfer `COMPENSATED`, source balance restored | clearing rejected or retries exhausted | expected behaviour; inspect `payment.failure_reason` and `GET /api/transfers/{id}/payment` |
| `409`/replay returns the first transfer | `Idempotency-Key` reused | send a new UUID per user intent |
| same `Idempotency-Key` with a different payload silently returns the old transfer | MVP behaviour | use a new key; stricter conflict detection is a documented extension |
| `400 INVALID_TRANSFER_STATE: same account` | source = target on `BANK001` | choose a different target |
| `422`/`400` for amount with 3 decimals | amounts are validated to ≤2 decimals | round the input |
| transfer to `…0000` rejected by the simulator | deliberate hook | use another beneficiary account |
| beneficiary containing `TIMEOUT` ends up `COMPENSATED` | deliberate slow-clearing hook exceeds the 2.5s read timeout | expected; demonstrates retry+compensation |
| `dailyTransferLimit` seems not cumulative | it is a per-transfer limit in this MVP | see `docs/05-saga-and-transactions.md` |
| target not credited for an external bank | only `BANK001` targets are internal | expected; the external house settles |
| duplicate `PAYMENT_COMPLETED` after `FAILED` does nothing | status guard | expected |
| payment stuck `PROCESSING` after a crash | processor died mid-call | recovered after 5 minutes by `recoverStuckPayments()` |

## 12.5 Kafka / outbox / DLQ

| Symptom | Cause | Fix |
| --- | --- | --- |
| `KafkaAdmin Could not configure topics` on startup | broker unavailable | harmless (`fail-fast=false`); start Kafka; publisher retries |
| outbox rows accumulate with `attempts > 0` | producer cannot reach the broker | check `KAFKA_BOOTSTRAP_SERVERS`, broker health; rows are retried every 2s |
| listener logs `DeserializationException` | malformed payload / wrong header | message is routed to `bank.saga.events.dlt`; inspect and replay manually |
| consumer group rebalances repeatedly | long handler > `max.poll.interval`, or pod restarts | handler is fast; check logs for exceptions |
| events processed twice | at-least-once delivery | should be deduped by `processed_event`; if not, check the inbox insert transaction |
| topic missing | auto-creation disabled on a real cluster | create `bank.saga.events` (3 partitions) and `bank.saga.events.dlt` |

Inspect:

```bash
docker compose exec kafka /opt/kafka/bin/kafka-consumer-groups.sh \
  --bootstrap-server localhost:9092 --describe --group payment-service
docker compose exec kafka /opt/kafka/bin/kafka-console-consumer.sh \
  --bootstrap-server localhost:9092 --topic bank.saga.events.dlt --from-beginning
```

## 12.6 Database

| Symptom | Cause | Fix |
| --- | --- | --- |
| `Unknown database 'bank_payments'` | init SQL did not run | recreate the MySQL volume; or create the DB manually |
| timezone-shifted timestamps | MySQL/session timezone not UTC | use `serverTimezone=UTC` in the JDBC URL and `--default-time-zone=+00:00` |
| UUID stored as binary/garbled | column type mismatch | migrations use `CHAR(36)`; do not mix with `BINARY(16)` |
| startup seed fails: `Incorrect string value: '\xA9\x0F…' for column …customer_id` | Hibernate bound the UUID as `BINARY(16)` into a `CHAR(36)` column | keep `hibernate.type.preferred_uuid_jdbc_type: CHAR` in `spring.jpa.properties` (already set in both services) |
| `Lock wait timeout` | a long transaction holds a row lock | keep network calls outside transactions (already done for clearing) |
| H2 test fails on reserved words | MySQL-specific column names | test profile uses MySQL mode; rename the column if you add one |
| `schema-validation` failure at startup | entity and migration diverged | add a migration; do not use `ddl-auto=update` in production |

Useful queries:

```sql
select status, count(*) from bank_accounts.transfer group by status;
select event_type, attempts, last_error from bank_accounts.outbox_event where published_at is null;
select status, attempts, next_attempt_at, failure_reason from bank_payments.payment;
select * from bank_accounts.processed_event order by processed_at desc limit 10;
```

## 12.7 Local (non-Docker) run

| Symptom | Cause | Fix |
| --- | --- | --- |
| `Communications link failure` to MySQL | XAMPP MySQL not started | `E:\software\xampp\mysql\bin\mysqld.exe` or the XAMPP control panel |
| `Public Key Retrieval is not allowed` | MySQL 8 auth | add `allowPublicKeyRetrieval=true` to the URL (already present) |
| `bank_accounts` missing | XAMPP init did not run the script | run `infra/mysql/init/01-databases.sql` as root |
| Kafka `UnknownHostException: kafka` | running outside Docker with compose config | set `KAFKA_BOOTSTRAP_SERVERS=localhost:9092` |
| services cannot find each other | defaults point at localhost, but ports differ | set `PAYMENT_SERVICE_URL`, `ACCOUNT_SERVICE_URL`, `CLEARING_SERVICE_URL` explicitly |
| `scripts/run-local.ps1` opens windows that close instantly | jar missing or port conflict | build first; run one module in the foreground to see the error |
| smoke test fails at login | gateway not up or wrong credentials | `curl http://localhost:8080/actuator/health`; use `teller1/Teller@123` |
| admin UI shows stale status | SAGA is asynchronous | wait a few seconds or click refresh; check the payment panel |

## 12.8 Kubernetes

| Symptom | Cause | Fix |
| --- | --- | --- |
| `ErrImageNeverPull` / `ImagePullBackOff` | image not in the cluster | build/load the image for your cluster (kind/minikube), or push to a registry |
| pod `Pending` | no storage class for the PVC | Docker Desktop/kind include one; otherwise install a provisioner |
| `CrashLoopBackOff` after a secret change | wrong JWT secret/DB password | `kubectl logs … --previous`, fix `bank-secrets`, restart |
| `bank.local` does not resolve | no hosts entry / no ingress | add `127.0.0.1 bank.local` or use `port-forward` |
| `503` from ingress | frontend/gateway not ready | `kubectl get pods`, `kubectl describe ingress` |
| MySQL data lost after deleting the StatefulSet | PVC retained/deleted intentionally | use `kubectl delete -k k8s` without deleting PVCs to keep data |
| probes fail forever on a slow laptop | initial delays too short | increase `initialDelaySeconds` in `k8s/*.yaml` |

## 12.9 Tests

| Symptom | Cause | Fix |
| --- | --- | --- |
| `No tests matching pattern` with `-Dit.test` | tests ran in another module | add `-Dfailsafe.failIfNoSpecifiedTests=false` |
| `cannot retry due to server authentication, in streaming mode` | `HttpURLConnection` reading a 401 body from a streamed POST | use the JDK HTTP client (already done in `AccountApiIT`) |
| test context takes ~60s | KafkaAdmin waiting for a broker | test profile sets `spring.kafka.admin.operation-timeout: 2s` |
| Mockito `UnnecessaryStubbingException` | stubbing shared by only some tests | `lenient()` for the shared setup (already done) |
| WireMock port/state leaks between tests | static server without reset | `WIREMOCK.resetAll()` in `@BeforeEach` |
| circuit breaker test fails after adding tests | breaker state shared | `circuitBreakerRegistry.circuitBreaker("clearingService").reset()` in setup |
| Angular spec fails on `localStorage` | browser storage unavailable in some runners | run with ChromeHeadless (configured) |

## 12.10 Getting more information

Enable debug logging for one run without editing files:

```bash
java -jar account-service/target/account-service-1.0.0.jar \
  --logging.level.com.bank.frontoffice=DEBUG \
  --logging.level.org.springframework.security=DEBUG
```

Or in `application.yml`:

```yaml
logging:
  level:
    com.bank.frontoffice: DEBUG
    org.springframework.kafka: WARN
    org.springframework.security: DEBUG
```

Correlation ids tie the whole chain together: the gateway returns `X-Correlation-Id`; every service log
line contains `[<correlationId>]`; the same id is a Kafka header. Grep one id across
`docker compose logs` to reconstruct a transfer:

```bash
docker compose logs | grep '5f1c2d3e-…'
```
