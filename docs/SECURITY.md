# Security

## Reporting a vulnerability

Please report privately: GitHub → *Security* → *Report a vulnerability*
(<https://github.com/lightnet19/markdownconverter/security/advisories/new>), as also listed in
`frontend/.well-known/security.txt`. Do not open public issues for vulnerabilities. Target: acknowledgement within
7 days, fix or mitigation plan within 30 days. (Repository owner: enable private vulnerability reporting in
*Settings → Code security* for the link to work.)

## Threat model (short)

Assets: the host and its network position; availability; users' documents and API keys. Untrusted: every upload, every
URL and the content behind it, every request header. Main threats and the control for each:

| Threat | Control |
|---|---|
| Path traversal / arbitrary file read | Static files via `StaticFiles` mount; tests in `tests/test_security.py` |
| SSRF through URL conversion or LLM base URL | `security/url_guard.py` (IP/DNS/port checks, redirect re-validation), LLM host allowlist, no redirects for the LLM client |
| Stored/reflected XSS from converted content | DOMPurify, no external images, CSP, no inline scripts or styles |
| Resource exhaustion (big/zip-bomb/slow files) | Body/file caps, ZIP and PDF limits, worker timeout with kill, semaphore, rate limits |
| Event-loop starvation | Conversion off the loop in worker processes |
| Secret leakage | Keys in `sessionStorage` by default; never logged or stored server-side; logs exclude content, names, IPs |
| Supply chain | Hash-locked requirements, Dependabot, `pip-audit` and `bandit` in CI, vendored JS with recorded hashes |
| Third-party data flows | Audio transcription off by default; see [privacy page](../frontend/privacy.html) |

Known residual risk: DNS rebinding between validation and connection for URL conversion (mitigate with an egress
firewall, see `DEPLOYMENT_VPS.md`); tracked in `ROADMAP.md`.

## Operational controls

CORS allowlist (`ALLOWED_ORIGINS`), security headers, optional HSTS, `/docs` off by default, minimal `/api/health`,
non-root container with read-only root filesystem in `compose.yaml`.
