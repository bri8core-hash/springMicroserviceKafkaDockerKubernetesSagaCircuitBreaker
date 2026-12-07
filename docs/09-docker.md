# 9. Docker

> **Status:** the Dockerfiles, compose file and scripts are complete and syntactically valid, but the
> container build could not be executed on the development machine because its Docker engine was not
> available. Treat image tags, layer caching and compose health ordering as untested in this
> environment; everything else (JVM startup, MySQL schema, Kafka flow) was verified with host
> processes — see [02-local-setup.md §2.11](02-local-setup.md#211-verified-local-run).

## 9.1 What gets containerised

| Image | Build context | Runtime base | Port | Purpose |
| --- | --- | --- | --- | --- |
| `bank/account-service:1.0.0` | repo root (`docker/Dockerfile.service`) | `eclipse-temurin:21-jre-jammy` | 8081 | customers, accounts, transfers, JWT issuing |
| `bank/payment-service:1.0.0` | repo root (`docker/Dockerfile.service`) | same | 8082 | clearing, payment state, SAGA participant |
| `bank/api-gateway:1.0.0` | repo root (`docker/Dockerfile.service`) | same | 8080 | routing, JWT termination |
| `bank/external-clearing-simulator:1.0.0` | repo root (`docker/Dockerfile.service`) | same | 8090 | fake clearing house with chaos hooks |
| `bank/frontend:1.0.0` | `frontend/` | `nginx:1.27-alpine` | 80 | Angular bundle + `/api/` reverse proxy |

Infrastructure images: `mysql:8.4` and `apache/kafka:3.9.1` (KRaft mode, no ZooKeeper).

## 9.2 The parameterised backend Dockerfile

`docker/Dockerfile.service` builds any of the four Spring Boot modules:

```dockerfile
FROM maven:3.9.9-eclipse-temurin-21 AS build
ARG MODULE
WORKDIR /workspace
COPY pom.xml ./
COPY bank-common/pom.xml bank-common/pom.xml
COPY account-service/pom.xml account-service/pom.xml
...
RUN mvn -B -q -pl "${MODULE}" -am dependency:go-offline
COPY bank-common/src bank-common/src
...
RUN mvn -B -pl "${MODULE}" -am -DskipTests package

FROM eclipse-temurin:21-jre-jammy AS runtime
ARG MODULE
ENV JAVA_OPTS="-XX:MaxRAMPercentage=75 -XX:+UseG1GC ..."
RUN apt-get ... curl && useradd --system app ...
COPY --from=build --chown=app:app /workspace/${MODULE}/target/*.jar /app/app.jar
USER app
ENTRYPOINT ["sh", "-c", "exec java $JAVA_OPTS -jar /app/app.jar"]
```

Design notes:

- the whole reactor's POMs are copied before `dependency:go-offline`, so dependency downloads are
  cached in a layer and only source changes invalidate the compile layer;
- `bank-common` is built in the same reactor (`-am`) because every service depends on it;
- the runtime image runs as non-root `app`, includes `curl` for health checks, and uses
  `MaxRAMPercentage=75` so the JVM respects container limits;
- `TZ=UTC` keeps timestamps consistent with MySQL (`--default-time-zone=+00:00`) and Kafka.

Build one image manually:

```bash
docker build -f docker/Dockerfile.service --build-arg MODULE=account-service -t bank/account-service:1.0.0 .
docker build -f docker/Dockerfile.service --build-arg MODULE=payment-service -t bank/payment-service:1.0.0 .
docker build -f docker/Dockerfile.service --build-arg MODULE=api-gateway -t bank/api-gateway:1.0.0 .
docker build -f docker/Dockerfile.service --build-arg MODULE=external-clearing-simulator -t bank/external-clearing-simulator:1.0.0 .
docker build -f frontend/Dockerfile -t bank/frontend:1.0.0 frontend
```

## 9.3 Compose topology

```
                    ┌──────────────┐
  localhost:4200 ──▶│   frontend   │ nginx :80
                    │  (Angular)   │  ├─ /api/ ──▶ api-gateway:8080
                    └──────────────┘
  localhost:8080 ──▶ api-gateway ──┬─▶ account-service:8081 ──▶ mysql:3306 (bank_accounts)
                                   │                            └─▶ kafka:9092
                                   └─▶ payment-service:8082 ──▶ mysql:3306 (bank_payments)
                                                               ├─▶ kafka:9092
                                                               └─▶ external-clearing-simulator:8090
```

`docker-compose.yml` details:

| Service | Published port | Depends on | Health check |
| --- | --- | --- | --- |
| `mysql` | `${MYSQL_PORT:-3306}` | – | `mysqladmin ping` |
| `kafka` | `9092` | – | `kafka-broker-api-versions.sh` |
| `external-clearing-simulator` | `${CLEARING_PORT:-8090}` | – | `/actuator/health` |
| `account-service` | `${ACCOUNT_PORT:-8081}` | mysql healthy, kafka healthy | `/actuator/health/readiness` |
| `payment-service` | `${PAYMENT_PORT:-8082}` | mysql, kafka, clearing healthy | readiness |
| `api-gateway` | `${GATEWAY_PORT:-8080}` | account + payment healthy | readiness |
| `frontend` | `${FRONTEND_PORT:-4200}:80` | gateway healthy | nginx `/healthz` |

Named volumes `mysql-data` and `kafka-data` persist state across `docker compose down` (use
`down -v` to wipe). MySQL initialisation runs `infra/mysql/init/01-databases.sql`, which creates
`bank_accounts`, `bank_payments`, and the `bankuser/bankpass` account.

Important environment variables (full list in `.env.example`):

| Variable | Used by | Default |
| --- | --- | --- |
| `JWT_SECRET` | all four JVMs | dev secret (override!) |
| `DB_URL`, `DB_USERNAME`, `DB_PASSWORD` | account, payment | `jdbc:mysql://mysql:3306/...`, `bankuser/bankpass` |
| `KAFKA_BOOTSTRAP_SERVERS` | account, payment | `kafka:9092` |
| `PAYMENT_SERVICE_URL` | account-service | `http://payment-service:8082` |
| `CLEARING_SERVICE_URL` | payment-service | `http://external-clearing-simulator:8090` |
| `ACCOUNT_SERVICE_URL`, `PAYMENT_SERVICE_URL` | gateway | service DNS names |
| `CLEARING_FAILURE_RATE` | simulator | `0.0` |
| `SEED_DATA` / `SEED_DEMO_DATA` | account-service | `true` |

## 9.4 Run the stack

```bash
cp .env.example .env          # optional; compose works without it
docker compose up -d --build  # first run: several minutes (Maven + npm downloads)
docker compose ps             # all services should become healthy
docker compose logs -f account-service payment-service
```

Then:

- UI: <http://localhost:4200> — sign in as `teller1 / Teller@123`
- API gateway: <http://localhost:8080>
- clearing simulator: <http://localhost:8090/api/v1/clearing/stats>
- MySQL: `localhost:3306`, user `bankuser`, password `bankpass`

Smoke test (requires PowerShell 7 or Windows PowerShell):

```powershell
pwsh scripts/smoke-test.ps1
```

It logs in, lists accounts, creates a transfer, waits 5 seconds and reads the SAGA/payment view.
Exit code is non-zero if any HTTP call fails.

Stop:

```bash
docker compose down            # keep data
docker compose down -v         # also delete MySQL/Kafka volumes
```

Rebuild after code changes:

```bash
docker compose build account-service payment-service api-gateway
docker compose up -d
```

## 9.5 Frontend image

`frontend/Dockerfile` is a two-stage build: Node 22 runs `npm ci` + `npm run build -- --configuration
production`; nginx serves `dist/bank-frontoffice-ui/browser`. `frontend/nginx.conf`:

- `try_files … /index.html` for Angular deep links;
- long cache for hashed assets;
- `/api/` proxied to `http://api-gateway:8080` with `X-Correlation-Id: $request_id`;
- `/healthz` for probes.

Because `/api` is same-origin in this setup, the browser never needs CORS in the containerised stack.

## 9.6 Health, startup order and shutdown

- `depends_on` uses `condition: service_healthy`, so Spring Boot only starts after MySQL accepts
  connections and Kafka answers an API-versions request.
- The services still tolerate a slow dependency: Kafka admin is non-fatal
  (`spring.kafka.admin.fail-fast=false`), Hikari retries, and the outbox publisher retries.
- All JVMs use `server.shutdown: graceful` with a 20-second phase timeout, so in-flight requests
  finish on `docker compose stop`.
- The clearing simulator is deterministic; set `CLEARING_FAILURE_RATE=0.3` to inject random 503s and
  watch retries/compensation in the UI.

## 9.7 Useful commands

```bash
docker compose ps
docker compose logs -f --tail=200 payment-service
docker compose exec mysql mysql -ubankuser -pbankpass -e 'select status,count(*) from bank_accounts.transfer group by status;'
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
docker compose exec kafka /opt/kafka/bin/kafka-console-consumer.sh \
  --bootstrap-server localhost:9092 --topic bank.saga.events --from-beginning --property print.headers=true
docker compose exec kafka /opt/kafka/bin/kafka-console-consumer.sh \
  --bootstrap-server localhost:9092 --topic bank.saga.events.dlt --from-beginning
docker stats --no-stream
```

## 9.8 Security notes and limits

- Images run as a non-root user and contain only a JRE, not a JDK or Maven.
- Secrets are passed as environment variables in compose. That is convenient for a demo but visible
  in `docker inspect`; use Docker secrets or an external secret manager otherwise.
- MySQL root password and JWT secret defaults are public in this repository. Change them for any
  shared environment.
- Kafka has no authentication or TLS (`PLAINTEXT`), and MySQL is exposed on the host. Do not publish
  these ports on an untrusted network.
- The compose file is a developer topology: one broker, one MySQL, one replica per service. The
  Kubernetes manifests are similarly single-replica; see [10-kubernetes.md](10-kubernetes.md).
