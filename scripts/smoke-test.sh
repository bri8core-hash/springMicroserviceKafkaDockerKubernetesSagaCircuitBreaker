#!/usr/bin/env bash
# End-to-end smoke test through the gateway. Requires curl and python3.
set -euo pipefail

GATEWAY="${GATEWAY:-http://localhost:8080}"
USERNAME="${USERNAME:-teller1}"
PASSWORD="${PASSWORD:-Teller@123}"

json() { python3 -c "import json,sys;print(json.load(sys.stdin)$1)"; }

TOKEN="$(curl -fsS -X POST "$GATEWAY/api/auth/login" \
  -H 'Content-Type: application/json' \
  -d "{\"username\":\"$USERNAME\",\"password\":\"$PASSWORD\"}" | json "['accessToken']")"

echo "Authenticated with a token of ${#TOKEN} characters"

KEY="$(python3 -c 'import uuid;print(uuid.uuid4())')"
RESPONSE="$(curl -fsS -X POST "$GATEWAY/api/transfers" \
  -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -H "Idempotency-Key: $KEY" \
  -d '{"sourceAccountNumber":"1000000001","targetAccountNumber":"1000000002","targetBankCode":"BANK001","beneficiaryName":"Smoke Test","amount":125.00,"currency":"INR","description":"smoke test"}')"

TRANSFER_ID="$(echo "$RESPONSE" | json "['id']")"
echo "Transfer $TRANSFER_ID created: $(echo "$RESPONSE" | json "['status']")"

echo 'Waiting 5s for the SAGA to settle...'
sleep 5

curl -fsS "$GATEWAY/api/transfers/$TRANSFER_ID" -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
curl -fsS "$GATEWAY/api/transfers/$TRANSFER_ID/payment" -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
