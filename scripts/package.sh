#!/usr/bin/env bash
# Produce a clean distributable zip, excluding build output and dependencies.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
out="${1:-$(dirname "$root")/bank-frontoffice-mvp.zip}"
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT

mkdir -p "$stage/bank-frontoffice-mvp"
tar -C "$root" \
  --exclude=target --exclude=node_modules --exclude=.angular --exclude=dist \
  --exclude=coverage --exclude=logs --exclude=.git --exclude=.idea --exclude=.vscode \
  --exclude='*.zip' --exclude='*.log' \
  -cf - . | tar -C "$stage/bank-frontoffice-mvp" -xf -

if [ -f "$out" ]; then rm -f "$out"; fi
(cd "$stage" && zip -qr "$out" bank-frontoffice-mvp)
echo "==> Created $out ($(du -h "$out" | cut -f1))"
