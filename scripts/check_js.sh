#!/usr/bin/env bash
# Syntax-check frontend JavaScript. Files are ES modules (or plain scripts), so check as .mjs.
set -euo pipefail
cd "$(dirname "$0")/../frontend/js"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
for f in *.js; do
  cp "$f" "$tmp/${f%.js}.mjs"
  node --check "$tmp/${f%.js}.mjs" || { echo "Syntax error in $f"; exit 1; }
done
echo "JS syntax OK ($(ls *.js | wc -l) files)"
