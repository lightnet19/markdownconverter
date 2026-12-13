# Roadmap

Completed work is in [`CHANGELOG.md`](../CHANGELOG.md); the remediation plan with per-task status is
[`AUDIT_DAN_RENCANA_PERBAIKAN.md`](AUDIT_DAN_RENCANA_PERBAIKAN.md). Early history is in [`archive/`](archive/).

## Open items

| Item | Notes |
|---|---|
| DNS pinning for URL conversion | Closes the remaining DNS-rebinding window; pair with an egress firewall (see `DEPLOYMENT_VPS.md`). |
| Dedicated encrypted-PDF detection | Return a clear "password-protected" error instead of a generic failure. |
| Translate per-file error strings | Request-level errors are translated in the UI; per-file strings are still English. |
| Pin GitHub Actions and base images by digest | Needs verified SHAs/digests; Dependabot proposes updates meanwhile. |
| Trivy, gitleaks, eslint/prettier in CI | Add once tool versions can be verified. |
| Enforce CSP (`CSP_ENFORCE=true`) | After a period of report-only with no violations in production. |
| Branch protection and secret scanning | Repository settings, see "Repository governance" in the plan (F5-09). |
