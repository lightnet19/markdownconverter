# Testing

Python 3.12. Install the locked dev dependencies once:

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install --require-hashes -r backend/requirements-dev.txt
```

## Layout

| Path | Purpose |
|---|---|
| `tests/test_api.py`, `test_utils.py`, `test_units.py` | API and unit tests |
| `tests/test_security.py` | Regression tests for traversal, SSRF, headers, LLM config |
| `tests/test_phase2.py` | Limits, worker pool, rate limiting |
| `tests/test_url_local.py` | URL conversion against a local server (no internet) |
| `tests/test_frontend_static.py` | i18n key coverage, no third-party scripts, vendor hashes, JS syntax |
| `tests/test_phase5.py` | Observability, audio policy, assets, deployment files |
| `tests/e2e/` | Playwright (Chromium): XSS, CSP, keyboard, RTL, history, axe accessibility |

## Commands

```bash
pytest tests -q                                   # default: excludes network and e2e markers
pytest tests --cov=backend --cov-report=term-missing   # gate: 85% minimum
pytest tests/e2e -m e2e                           # browser tests (starts the app itself)
pytest -m network                                 # tests that need internet
ruff format --check backend tests && ruff check backend tests && mypy backend
bash scripts/check_js.sh                          # node --check on frontend/js/*.js
npm ci --ignore-scripts && npm run lint:js        # ESLint (correctness rules; config in eslint.config.js)
```

CI also runs gitleaks (full history, config in `.gitleaks.toml`) and Trivy (Dockerfile/compose config and the built
image; ignores go in `.trivyignore` with a reason). Both run from images pinned by digest in `.github/tools/*/Dockerfile`,
not from marketplace actions; Dependabot proposes updates. A finding is fixed, not ignored: add an ID to
`.trivyignore` only with a comment on why it does not apply and when to revisit it.

Set `E2E_CHROMIUM=/path/to/chromium` if Playwright's own browser is not installed. Never skip or loosen a failing test to
get CI green; fix the cause. After deploying, run `scripts/smoke_security.sh <base-url>`.
