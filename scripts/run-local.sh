#!/usr/bin/env bash
# Start infrastructure with Docker, then launch the Spring Boot jars on the host.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p logs

JWT_SECRET="${JWT_SECRET:-bfo-local-dev-jwt-secret-change-me-in-production-0123456789}"
KAFKA_BOOTSTRAP_SERVERS="${KAFKA_BOOTSTRAP_SERVERS:-localhost:9092}"

echo "==> Starting MySQL, Kafka and clearing simulator"
docker compose up -d mysql kafka external-clearing-simulator

ACCOUNT_JAR="$(find "$ROOT/account-service/target" -maxdepth 1 -name 'account-service-*.jar' ! -name '*.original' | head -n1)"
PAYMENT_JAR="$(find "$ROOT/payment-service/target" -maxdepth 1 -name 'payment-service-*.jar' ! -name '*.original' | head -n1)"
GATEWAY_JAR="$(find "$ROOT/api-gateway/target" -maxdepth 1 -name 'api-gateway-*.jar' ! -name '*.original' | head -n1)"

if [[ -z "$ACCOUNT_JAR" || -z "$PAYMENT_JAR" || -z "$GATEWAY_JAR" ]]; then
  echo "Missing jars. Run scripts/build.sh first." >&2
  exit 1
fi

echo "==> Starting account-service"
SERVER_PORT=8081 \
DB_URL='jdbc:mysql://localhost:3306/bank_accounts?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=UTC' \
DB_USERNAME="${DB_USERNAME:-bankuser}" DB_PASSWORD="${DB_PASSWORD:-bankpass}" \
KAFKA_BOOTSTRAP_SERVERS="$KAFKA_BOOTSTRAP_SERVERS" PAYMENT_SERVICE_URL='http://localhost:8082' \
JWT_SECRET="$JWT_SECRET" \
nohup java -jar "$ACCOUNT_JAR" > logs/account-service.log 2>&1 &

echo "==> Starting payment-service"
SERVER_PORT=8082 \
DB_URL='jdbc:mysql://localhost:3306/bank_payments?useSSL=false&allowPublicKeyRetrieval=true&serverTimezone=UTC' \
DB_USERNAME="${DB_USERNAME:-bankuser}" DB_PASSWORD="${DB_PASSWORD:-bankpass}" \
KAFKA_BOOTSTRAP_SERVERS="$KAFKA_BOOTSTRAP_SERVERS" CLEARING_SERVICE_URL='http://localhost:8090' \
JWT_SECRET="$JWT_SECRET" \
nohup java -jar "$PAYMENT_JAR" > logs/payment-service.log 2>&1 &

echo "==> Starting api-gateway"
SERVER_PORT=8080 \
ACCOUNT_SERVICE_URL='http://localhost:8081' PAYMENT_SERVICE_URL='http://localhost:8082' \
JWT_SECRET="$JWT_SECRET" \
nohup java -jar "$GATEWAY_JAR" > logs/api-gateway.log 2>&1 &

echo "==> Frontend: cd frontend && npm start"
echo "Logs: $ROOT/logs"
