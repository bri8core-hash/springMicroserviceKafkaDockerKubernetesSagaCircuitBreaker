# 10. Kubernetes

> **Status:** the manifests are provided as deployment assets but were not applied to a live cluster
> during this build (no reachable Docker/Kubernetes engine). They mirror the compose topology, which
> was itself verified with host processes.

## 10.1 What is in `k8s/`

| File | Contents |
| --- | --- |
| `namespace.yaml` | namespace `bank-frontoffice` |
| `config.yaml` | `ConfigMap bank-config` + `Secret bank-secrets` |
| `mysql.yaml` | headless Service + StatefulSet, 5Gi PVC, init SQL ConfigMap |
| `kafka.yaml` | headless Service + StatefulSet (KRaft, single node), 5Gi PVC |
| `apps.yaml` | Deployments + Services for account-service, payment-service, external-clearing-simulator, api-gateway |
| `frontend.yaml` | nginx Deployment + Service (port 80) |
| `ingress.yaml` | nginx Ingress for `bank.local` → frontend |
| `kustomization.yaml` | applies everything with the namespace and common labels |

The manifests mirror the compose topology. Every workload is `replicas: 1`, has readiness/liveness
probes and CPU/memory requests+limits.

## 10.2 Prerequisites

- a Kubernetes cluster (Docker Desktop → Settings → Kubernetes → Enable, or kind/minikube);
- `kubectl` pointed at that cluster (`kubectl config current-context`);
- the five application images built locally (section 10.3);
- an nginx ingress controller **only if** you want the `bank.local` Ingress; port-forwarding works
  without it.

Check:

```bash
kubectl version --client
kubectl cluster-info
```

## 10.3 Build and make images available

Build the images with the same tags the manifests use:

```bash
docker build -f docker/Dockerfile.service --build-arg MODULE=account-service -t bank/account-service:1.0.0 .
docker build -f docker/Dockerfile.service --build-arg MODULE=payment-service -t bank/payment-service:1.0.0 .
docker build -f docker/Dockerfile.service --build-arg MODULE=api-gateway -t bank/api-gateway:1.0.0 .
docker build -f docker/Dockerfile.service --build-arg MODULE=external-clearing-simulator -t bank/external-clearing-simulator:1.0.0 .
docker build -f frontend/Dockerfile -t bank/frontend:1.0.0 frontend
```

- **Docker Desktop Kubernetes** shares the Docker image store, so `imagePullPolicy: IfNotPresent`
  finds them directly.
- **kind**: `kind load docker-image bank/account-service:1.0.0 bank/payment-service:1.0.0 bank/api-gateway:1.0.0 bank/external-clearing-simulator:1.0.0 bank/frontend:1.0.0`
- **minikube**: `minikube image load bank/account-service:1.0.0` (etc.), or build inside
  `eval $(minikube docker-env)`.
- Any real cluster: push the images to a registry and change the `image:` fields.

## 10.4 Deploy

```bash
kubectl apply -k k8s
kubectl -n bank-frontoffice get pods -w
```

Expected order: MySQL and Kafka become ready first; the services wait via probes and retry anyway;
the clearing simulator starts immediately; gateway and frontend come up last. First start can take
2–3 minutes (image start + Flyway + Kafka group join).

Useful status commands:

```bash
kubectl -n bank-frontoffice get all
kubectl -n bank-frontoffice get pvc
kubectl -n bank-frontoffice describe pod -l app=account-service
kubectl -n bank-frontoffice logs -f deploy/account-service
kubectl -n bank-frontoffice logs -f deploy/kafka
```

If a pod is stuck in `ImagePullBackOff`/`ErrImageNeverPull`, the image is not visible to the cluster —
see 10.3. If it is `CrashLoopBackOff`, read the previous logs:
`kubectl -n bank-frontoffice logs deploy/account-service --previous`.

## 10.5 Access the application

### Option A — port-forward (no ingress needed)

```bash
# frontend
kubectl -n bank-frontoffice port-forward svc/frontend 4200:80
# gateway (for curl/smoke test)
kubectl -n bank-frontoffice port-forward svc/api-gateway 8080:8080
```

Open <http://localhost:4200>, sign in as `teller1 / Teller@123`, then run:

```powershell
pwsh scripts/smoke-test.ps1 -Gateway http://localhost:8080
```

### Option B — Ingress

Install an ingress controller (Docker Desktop users can use the nginx ingress manifest), then:

```bash
kubectl apply -f k8s/ingress.yaml
# map the host locally (Windows: C:\Windows\System32\drivers\etc\hosts)
# 127.0.0.1 bank.local
```

Open <http://bank.local>. The Ingress routes `/` to the frontend Service; nginx inside the frontend
pod proxies `/api/` to `api-gateway:8080`, exactly as in compose.

Check the Ingress address with `kubectl -n bank-frontoffice get ingress`.

## 10.6 Configuration

Environment is injected from `ConfigMap bank-config` + `Secret bank-secrets`:

```yaml
# ConfigMap
DB_USERNAME: bankuser
KAFKA_BOOTSTRAP_SERVERS: kafka:9092
BANK_CODE: BANK001
SEED_DATA: "true"
SEED_DEMO_DATA: "true"
CORS_ALLOWED_ORIGINS: "http://bank.local,http://localhost:4200,http://localhost:8080"
LOG_FILE: /app/logs/application.log

# Secret
DB_PASSWORD: bankpass
MYSQL_ROOT_PASSWORD: rootpass
JWT_SECRET: bfo-local-dev-jwt-secret-change-me-in-production-0123456789
```

Change secrets before sharing the cluster:

```bash
kubectl -n bank-frontoffice create secret generic bank-secrets \
  --from-literal=DB_PASSWORD='…' \
  --from-literal=MYSQL_ROOT_PASSWORD='…' \
  --from-literal=JWT_SECRET="$(openssl rand -base64 48)" \
  --dry-run=client -o yaml | kubectl apply -f -
kubectl -n bank-frontoffice rollout restart deploy
```

Kafka advertises `kafka:9092`, which resolves inside the namespace. MySQL is reachable as
`mysql:3306`. The clearing simulator is `external-clearing-simulator:8090`.

## 10.7 Probes and resources

| Workload | Readiness | Liveness | Requests / limits |
| --- | --- | --- | --- |
| account-service | `/actuator/health/readiness` (35s delay) | liveness (90s) | 200m/512Mi – 1 CPU/1Gi |
| payment-service | same | same | same |
| api-gateway | readiness (20s) | liveness (60s) | 100m/256Mi – 500m/768Mi |
| clearing simulator | readiness (15s) | liveness (60s) | 100m/256Mi – 500m/512Mi |
| frontend | `GET /healthz` (5s) | `/healthz` (30s) | 50m/64Mi – 250m/192Mi |
| mysql | `mysqladmin ping` (20s) | ping (60s) | 250m/512Mi – 1 CPU/1Gi |
| kafka | broker API versions | – | 250m/512Mi – 1 CPU/1Gi |

The long initial delays exist because Flyway migrations and Kafka group joins are not instant on a
laptop. Tune them down for a fast cluster.

## 10.8 Operations

```bash
# rollout a new image
kubectl -n bank-frontoffice set image deploy/account-service account-service=bank/account-service:1.0.1
kubectl -n bank-frontoffice rollout status deploy/account-service

# roll back
kubectl -n bank-frontoffice rollout undo deploy/account-service

# restart after a ConfigMap/Secret change
kubectl -n bank-frontoffice rollout restart deploy/account-service deploy/payment-service deploy/api-gateway

# scale (see caveat)
kubectl -n bank-frontoffice scale deploy/api-gateway --replicas=2

# logs
kubectl -n bank-frontoffice logs deploy/payment-service --tail=200 -f

# a shell inside MySQL
kubectl -n bank-frontoffice exec -it statefulset/mysql -- \
  mysql -ubankuser -pbankpass -e 'select status,count(*) from bank_accounts.transfer group by status;'

# Kafka topics / DLT
kubectl -n bank-frontoffice exec -it statefulset/kafka -- \
  /opt/kafka/bin/kafka-topics.sh --bootstrap-server localhost:9092 --list
```

### Scaling caveat

The gateway and frontend are stateless and scale freely. The business services are *mostly* safe to
scale, but the MVP is sized for one replica:

- `account-service` and `payment-service` share a Kafka consumer group, so partitions are
  redistributed and events are not processed twice by different consumers. `bank.saga.events` has 3
  partitions, capping useful consumer parallelism at 3.
- `payment-service` also has a `@Scheduled` processor that polls the database. `PaymentStateService.claim`
  guards with optimistic locking, so two replicas may race but only one transition wins; the loser
  skips the payment. It is correct but inefficient; a leader election or ShedLock would be the next
  step.
- MySQL and Kafka are single StatefulSet replicas with `ReadWriteOnce` PVCs. This is a demo topology,
  not HA. Production needs an operator/cloud service, replication factor ≥ 3 and anti-affinity.

## 10.9 Teardown

```bash
kubectl delete -k k8s
# PVCs created by StatefulSets are retained by default:
kubectl -n bank-frontoffice get pvc
kubectl -n bank-frontoffice delete pvc data-mysql-0 data-kafka-0
```

Delete the namespace to remove everything:

```bash
kubectl delete namespace bank-frontoffice
```

## 10.10 Why these choices

- **StatefulSets for MySQL/Kafka** give stable DNS (`mysql`, `kafka`) and persistent volumes, which
  the services need.
- **Kustomize** avoids templating a chart for seven small manifests; `kubectl apply -k k8s` is the
  whole workflow.
- **ConfigMap + Secret** rather than baking configuration into images keeps the same image usable in
  compose and Kubernetes.
- **No service mesh / no Eureka**: service DNS plus explicit URLs (`PAYMENT_SERVICE_URL`, …) is
  enough for a two-service MVP and avoids a discovery dependency. See the trade-off discussion in
  [01-architecture.md](01-architecture.md).
