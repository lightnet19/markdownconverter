#!/usr/bin/env bash
# Smoke test for Phase 0 security fixes.
# Usage: bash scripts/smoke_security.sh https://your-domain   (or http://127.0.0.1:8000)
# Needs bash and curl (Linux, macOS, WSL, or Git Bash on Windows). Prints PASS/FAIL per check and
# exits 1 if any check fails.
# Run it only AFTER the fixed version is deployed: against a vulnerable version, the SSRF probes
# below would make that server request internal addresses.
set -uo pipefail
BASE="${1:?usage: $0 <base-url>}"
fail=0

pass() { echo "PASS  $1"; }
bad()  { echo "FAIL  $1"; fail=1; }

# Expect a body NOT to contain a marker
no_leak() { # desc, path, marker
  if curl -s --path-as-is "$BASE$2" | grep -aq "$3"; then bad "$1"; else pass "$1"; fi
}
status_is() { # desc, expected, curl args...
  local desc="$1" want="$2"; shift 2
  local got; got=$(curl -s -o /dev/null -w '%{http_code}' --path-as-is "$@")
  if [ "$got" = "$want" ]; then pass "$desc"; else bad "$desc (got $got, want $want)"; fi
}

no_leak "traversal %2e%2e -> /etc/passwd"  "/%2e%2e/%2e%2e/%2e%2e/%2e%2e/etc/passwd" "root:"
no_leak "traversal ..%2f -> /etc/passwd"   "/..%2f..%2f..%2f..%2fetc%2fpasswd" "root:"
no_leak "traversal -> backend source"      "/%2e%2e/backend/app.py" "import logging"
status_is "unknown API route is 404" 404 "$BASE/api/does-not-exist"
status_is "frontend index served" 200 "$BASE/"

for u in "http://user@127.0.0.1/" "http://0/" "http://169.254.169.254/latest/meta-data/" \
         "http://[::1]/" "http://2130706433/" "http://localhost./"; do
  status_is "SSRF blocked: $u" 422 -X POST "$BASE/api/convert/url" \
    -H 'Content-Type: application/json' -d "{\"url\":\"$u\"}"
done

status_is "LLM base URL (metadata IP) rejected" 422 -X POST "$BASE/api/convert/url" \
  -H 'Content-Type: application/json' -H 'X-LLM-API-Key: sk-test12345' \
  -H 'X-LLM-Base-URL: http://169.254.169.254/' -d '{"url":"https://example.com"}'
status_is "LLM base URL (non-allowlisted) rejected" 422 -X POST "$BASE/api/convert/url" \
  -H 'Content-Type: application/json' -H 'X-LLM-API-Key: sk-test12345' \
  -H 'X-LLM-Base-URL: https://evil.example.com/v1' -d '{"url":"https://example.com"}'

if curl -s "$BASE/index.html" | grep -q "cdn.jsdelivr.net"; then bad "no third-party CDN scripts"; else pass "no third-party CDN scripts"; fi

exit $fail
