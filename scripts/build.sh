#!/usr/bin/env bash
# Build the Java reactor and the Angular frontend.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "==> Maven verify"
mvn -B clean verify

if [[ "${SKIP_FRONTEND:-false}" != "true" ]]; then
  echo "==> Angular build"
  cd "$ROOT/frontend"
  npm ci
  npm run build
fi

echo "==> Done"
