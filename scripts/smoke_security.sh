#!/usr/bin/env bash
# Smoke test for Phase 0 security fixes.
# Usage: bash scripts/smoke_security.sh https://your-domain   (or http://127.0.0.1:8000)
# The script sends 9 URL-conversion requests; the default limit is 10 per minute per IP, so wait
# 60 seconds before running it again or you will see spurious FAIL (HTTP 429) lines.
# Set SMOKE_PUBLIC_URL=0 to skip the check that fetches https://example.com (it waits up to 90 s by default,
# SMOKE_URL_TIMEOUT=<seconds> changes that; the first conversion after a deploy is slow).
# Needs bash and curl (Linux, macOS, WSL, or Git Bash on Windows). Prints PASS/FAIL per check and
# exits 1 if any check fails.
# Run it only AFTER the fixed version is deployed: against a vulnerable version, the SSRF probes
# below would make that server request internal addresses.
set -uo pipefail
BASE="${1:?usage: $0 <base-url>}"
fail=0
warned=0

pass() { echo "PASS  $1"; }
bad()  { echo "FAIL  $1"; fail=1; }
warn() { echo "WARN  $1"; warned=1; }

# Expect a body NOT to contain a marker. No HTTP response at all (code 000: blocked network,
# DNS failure, TLS error) is a FAIL: an empty body proves nothing.
no_leak() { # desc, path, marker
  local tmp code; tmp=$(mktemp)
  code=$(curl -s -o "$tmp" -w '%{http_code}' --path-as-is "$BASE$2")
  if [ "$code" = "000" ]; then bad "$1 (no response from server)"
  elif grep -aq "$3" "$tmp"; then bad "$1"
  else pass "$1"; fi
  rm -f "$tmp"
}
status_is() { # desc, expected, curl args...
  local desc="$1" want="$2"; shift 2
  local got; got=$(curl -s -o /dev/null -w '%{http_code}' --path-as-is "$@")
  if [ "$got" = "$want" ]; then pass "$desc"; else bad "$desc (got $got, want $want)"; fi
}
# Like status_is, but a 403 from Cloudflare's edge (WAF) counts as a WARN: the request never reached
# the app, so the app-level rejection is NOT verified here (CI and local runs cover it).
status_is_edge_ok() { # desc, expected, curl args...
  local desc="$1" want="$2"; shift 2
  local hdr; hdr=$(mktemp)
  local got; got=$(curl -s -o /dev/null -D "$hdr" -w '%{http_code}' --path-as-is "$@")
  if [ "$got" = "$want" ]; then pass "$desc"
  elif [ "$got" = "403" ] && grep -aiq '^server: cloudflare' "$hdr"; then
    warn "$desc (blocked by the Cloudflare edge before reaching the app)"
  else bad "$desc (got $got, want $want)"; fi
  rm -f "$hdr"
}

no_leak "traversal %2e%2e -> /etc/passwd"  "/%2e%2e/%2e%2e/%2e%2e/%2e%2e/etc/passwd" "root:"
no_leak "traversal ..%2f -> /etc/passwd"   "/..%2f..%2f..%2f..%2fetc%2fpasswd" "root:"
no_leak "traversal -> backend source"      "/%2e%2e/backend/app.py" "import logging"
status_is "unknown API route is 404" 404 "$BASE/api/does-not-exist"
status_is "frontend index served" 200 "$BASE/"

for u in "http://user@127.0.0.1/" "http://0/" "http://169.254.169.254/latest/meta-data/" \
         "http://[::1]/" "http://2130706433/" "http://localhost./"; do
  status_is_edge_ok "SSRF blocked: $u" 422 -X POST "$BASE/api/convert/url" \
    -H 'Content-Type: application/json' -d "{\"url\":\"$u\"}"
done

status_is "LLM base URL (metadata IP) rejected" 422 -X POST "$BASE/api/convert/url" \
  -H 'Content-Type: application/json' -H 'X-LLM-API-Key: sk-test12345' \
  -H 'X-LLM-Base-URL: http://169.254.169.254/' -d '{"url":"https://example.com"}'
status_is "LLM base URL (non-allowlisted) rejected" 422 -X POST "$BASE/api/convert/url" \
  -H 'Content-Type: application/json' -H 'X-LLM-API-Key: sk-test12345' \
  -H 'X-LLM-Base-URL: https://evil.example.com/v1' -d '{"url":"https://example.com"}'

# Positive check: a real public page still converts (guards against over-blocking by DNS pinning).
# Needs outbound internet from the server; skip with SMOKE_PUBLIC_URL=0 (e.g. offline CI).
if [ "${SMOKE_PUBLIC_URL:-1}" != "0" ]; then
  # The first conversion after a deploy starts the worker processes and loads models: ~36 s was seen in
  # production logs on a small plan, so allow 90 s (override with SMOKE_URL_TIMEOUT).
  if curl -s -m "${SMOKE_URL_TIMEOUT:-90}" -X POST "$BASE/api/convert/url" -H 'Content-Type: application/json' \
       -d '{"url":"https://example.com"}' | grep -q '"error":null'; then
    pass "public URL conversion works"
  else
    bad "public URL conversion works"
  fi
fi

if curl -s "$BASE/index.html" | grep -q "cdn.jsdelivr.net"; then bad "no third-party CDN scripts"; else pass "no third-party CDN scripts"; fi

if [ "$warned" = 1 ]; then
  echo "NOTE  WARN lines mean an edge WAF answered instead of the app. The probe was blocked, but the app's own"
  echo "      rejection of that input was not exercised against this host."
fi
exit $fail
