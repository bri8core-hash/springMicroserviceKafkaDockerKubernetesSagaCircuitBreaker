# 2. Local setup

This chapter assumes Windows with the tools installed under `E:\software\Java`, but every step has a
macOS/Linux equivalent.

## 2.1 Required software

| Tool | Version used | Purpose |
| --- | --- | --- |
| JDK | Temurin 21.0.x | compile/run all Java modules |
| Maven | 3.9.9 | reactor build, tests |
| Node.js | 22.x | Angular tooling |
| npm | 10.x | frontend dependencies |
| MySQL | 8.0+ (8.4 tested, XAMPP works) | persistence |
| Kafka | 3.9.x (KRaft mode) | event backbone |
| Docker Desktop | recent | optional: infra + full stack |
| kubectl | 1.29+ | optional: Kubernetes deployment |
| Chrome | recent | Karma headless tests |

Verify:

```powershell
java -version           # 21.x
mvn -v                  # 3.9.x, Java 21
node -v                 # v22.x
npm -v                  # 10.x
kubectl version --client
```

### Installing under E:\software\Java (Windows)

1. **JDK 21** — download the Temurin 21 zip, extract to `E:\software\Java\jdk-21`, then:
   ```powershell
   [Environment]::SetEnvironmentVariable('JAVA_HOME','E:\software\Java\jdk-21','User')
   [Environment]::SetEnvironmentVariable('Path',$env:Path + ';E:\software\Java\jdk-21\bin','User')
   ```
2. **Maven 3.9.9** — extract to `E:\software\Java\apache-maven-3.9.9`, add `bin` to `Path`.
   Set `MAVEN_HOME` to the same directory.
3. **Node 22** — install the MSI or extract the zip to `E:\software\Java\node-v22`, add it to `Path`.
4. **Kafka 3.9.1** — extract `kafka_2.13-3.9.1.tgz` to `E:\software\Java\kafka_2.13-3.9.1`.
   Kafka needs Java, which is already on `Path`.
5. **MySQL** — the existing XAMPP installation is enough:
   `E:\software\xampp\mysql\bin\mysqld.exe`.

Open a new terminal after changing environment variables.

## 2.2 Database

### Option A — XAMPP MySQL

```powershell
# start the server (leave the window open, or install it as a service)
E:\software\xampp\mysql\bin\mysqld.exe --console

# in another terminal, create schemas and the application user
E:\software\xampp\mysql\bin\mysql.exe -u root -p < infra\mysql\init\01-databases.sql
```

The script creates `bank_accounts`, `bank_payments` and user `bankuser` / `bankpass`.
Flyway creates all tables on first startup; do not create tables manually.

### Option B — MySQL in Docker

```bash
docker compose up -d mysql
```

The init script is mounted at `/docker-entrypoint-initdb.d`, so the databases and user are created the
first time the volume is initialised. If you change the script, remove the volume:
`docker compose down -v`.

### Verify

```powershell
mysql -u bankuser -pbankpass -e "SHOW DATABASES;"
```

You should see both `bank_accounts` and `bank_payments`.

## 2.3 Kafka (KRaft, no ZooKeeper)

### Option A — Docker (recommended)

```bash
docker compose up -d kafka
docker compose ps kafka        # wait for "healthy"
```

### Option B — local Kafka under E:\software\Java

```powershell
cd E:\software\Java\kafka_2.13-3.9.1

# one-time: format the KRaft storage directory
bin\windows\kafka-storage.bat random-uuid
bin\windows\kafka-storage.bat format -t <the-uuid> -c config\kraft\server.properties

# start the broker
bin\windows\kafka-server-start.bat config\kraft\server.properties
```

Check that the broker is reachable:

```powershell
bin\windows\kafka-topics.bat --bootstrap-server localhost:9092 --list
```

The topics `bank.saga.events` and `bank.saga.events.dlt` are created by the applications on startup.
The services tolerate Kafka being absent at boot (`spring.kafka.admin.fail-fast=false`) and reconnect;
the outbox publisher keeps events until the broker is available.

## 2.4 Environment variables

Nothing is mandatory for a default local run, because every property has a development default. Copy
`.env.example` to `.env` when using Docker Compose; for host runs set the variables in the shell or in
your IDE run configuration:

```powershell
$env:JWT_SECRET            = 'bfo-local-dev-jwt-secret-change-me-in-production-0123456789'
$env:DB_URL                = 'jdbc:mysql://localhost:3306/bank_accounts?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=UTC'
$env:DB_USERNAME           = 'bankuser'
$env:DB_PASSWORD           = 'bankpass'
$env:KAFKA_BOOTSTRAP_SERVERS = 'localhost:9092'
$env:PAYMENT_SERVICE_URL   = 'http://localhost:8082'
```

payment-service uses the same variables with `DB_URL` pointing at `bank_payments` and
`CLEARING_SERVICE_URL=http://localhost:8090`. The gateway uses `ACCOUNT_SERVICE_URL` and
`PAYMENT_SERVICE_URL`. The JWT secret must be identical everywhere and at least 32 bytes.

## 2.5 Running the backend

### Maven reactor

```bash
mvn -B clean package -DskipTests
```

Then start each module in its own terminal (order does not strictly matter):

```bash
mvn -pl external-clearing-simulator spring-boot:run
mvn -pl account-service spring-boot:run
mvn -pl payment-service spring-boot:run
mvn -pl api-gateway spring-boot:run
```

On Windows each `mvn` needs its own shell; environment variables set in one shell do not propagate.

### Scripts

```powershell
mvn -B clean package -DskipTests
pwsh scripts/run-local.ps1 -SkipInfra     # assumes MySQL/Kafka already running
```

> `pwsh` is PowerShell 7+. On a machine with only Windows PowerShell, use
> `powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run-local.ps1 -SkipInfra` (the same
> applies to `smoke-test.ps1`, `build.ps1` and `package.ps1`).

`scripts/run-local.ps1` starts three PowerShell windows with the correct env vars and jars.
`scripts/run-local.sh` additionally starts MySQL, Kafka and clearing with Docker.

### Verify the backend

```powershell
curl http://localhost:8080/actuator/health
curl -X POST http://localhost:8080/api/auth/login -H "Content-Type: application/json" `
     -d '{"username":"teller1","password":"Teller@123"}'
```

The login response contains `accessToken`, `expiresInSeconds`, `username`, `fullName`, `roles`.

## 2.6 Running the frontend

```bash
cd frontend
npm ci
npm start          # ng serve, http://localhost:4200
```

`proxy.conf.json` forwards `/api` to `http://localhost:8080`, so no CORS configuration is needed during
development and the SPA can keep relative URLs.

Production build:

```bash
npm run build      # dist/bank-frontoffice-ui/browser
```

## 2.7 First-run data

With `SEED_DATA=true` (default) account-service creates:

- users `teller1` (TELLER), `manager1` (MANAGER), `admin` (ADMIN) — BCrypt hashes, passwords
  `Teller@123`, `Manager@123`, `Admin@123`
- with `SEED_DEMO_DATA=true`: three customers and three accounts - `1000000001` (INR current),
  `1000000002` and `1000000003` (INR savings) - each with an opening `DEPOSIT` transaction

Seeding is idempotent **per row**: users are keyed by username, customers by customer number and
accounts by account number. A run that fails halfway converges on the next start instead of relying
on an empty-table count.

## 2.8 Full smoke test

```powershell
pwsh scripts/smoke-test.ps1
```

It logs in, lists accounts, initiates a transfer with a fresh idempotency key, waits five seconds,
reads the final SAGA state and the payment view, and prints payment statistics. Expected end state for
`1000000001 → 1000000002`: transfer `COMPLETED`, payment `SUCCESS`.

To see compensation:

```powershell
pwsh scripts/smoke-test.ps1 -TargetAccount 1000000000    # ends in 0000 -> rejection
```

Expect transfer `COMPENSATED`, payment `FAILED`, source balance restored.

## 2.9 Ports

| Port | Process |
| --- | --- |
| 8080 | api-gateway |
| 8081 | account-service |
| 8082 | payment-service |
| 8090 | external-clearing-simulator |
| 9092 | Kafka broker |
| 3306 | MySQL |
| 4200 | Angular dev server / frontend container |

If a port is taken, override `SERVER_PORT` (services) or `GATEWAY_PORT`/`ACCOUNT_PORT`/… (compose).
Remember to update `PAYMENT_SERVICE_URL`, `ACCOUNT_SERVICE_URL` and the frontend proxy accordingly.

## 2.10 Stopping and cleaning

```bash
# host processes: Ctrl+C in each terminal
docker compose down            # keep volumes
docker compose down -v         # delete MySQL and Kafka data
```

To reset the application data only, drop and recreate the two databases; Flyway re-applies
`V1__init.sql`, and the seeder repopulates demo data.

## 2.11 Verified local run

The stack used for the final verification of this repository:

| Process | Command (abridged) |
| --- | --- |
| Kafka 3.9.1 KRaft | `java -cp "$K\libs\*" kafka.Kafka config\kraft\bfo-server.properties` |
| MySQL | XAMPP MariaDB 10.4 on `localhost:3306` |
| clearing simulator | `java -jar external-clearing-simulator\target\external-clearing-simulator-1.0.0.jar` |
| account-service | `java -jar account-service\target\account-service-1.0.0.jar` |
| payment-service | `java -jar payment-service\target\payment-service-1.0.0.jar` |
| api-gateway | `java -jar api-gateway\target\api-gateway-1.0.0.jar` |

Observed results:

```text
==> Initiating transfer 125 from 1000000001 to 1000000002
Transfer TRF51177942LO created with status DEBITED
Transfer status: COMPLETED (external ref: CLR-8E23B236-974)
Payment status: SUCCESS, attempts: 1

==> transfer 75 to 9999990000 (closed beneficiary)
after 6s -> COMPENSATED, payment FAILED (422), source balance restored

==> transfer 50 with beneficiary name "TIMEOUT Corp"
after 18s -> COMPENSATED, payment FAILED (attempts=3, circuit breaker OPEN)
source balance restored
```

Two environment notes from that machine:

- XAMPP ships MariaDB, not MySQL. It is close enough for a demo (Flyway logs `MySQL 5.5`), but the
  supported target is MySQL 8.4 as pinned in compose/Kubernetes.
- The bundled MariaDB's grant tables were corrupt (`ERROR 1034: Index for table 'db' is corrupt`), so
  `bankuser` could not be granted access. The app was therefore started with
  `--spring.datasource.username=root --spring.datasource.password=` (empty root password) instead of
  the default `bankuser/bankpass`. On a clean MySQL, use the defaults and do not pass those flags.
  Note that in PowerShell `$env:DB_PASSWORD=''` removes the variable, so the YAML default wins; use
  the `--spring.datasource.password=` command-line argument for an empty password.
