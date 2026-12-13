# Changelog

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions follow SemVer; the version
lives in `backend/__init__.py`. Release: bump it, move "Unreleased" below, tag `vX.Y.Z`.

## [Unreleased]

### Added
- Privacy page (`/privacy.html`, EN + ID), `security.txt`, and self-hosted Inter/Fira Code fonts (no Google Fonts; CSP
  no longer allows Google hosts).
- Structured JSON logs and access log without content, file names, query strings, IPs or `X-LLM-*`; `/metrics`
  (Prometheus text) enabled only with `METRICS_TOKEN`. New env: `LOG_FORMAT`, `LOG_LEVEL`, `METRICS_TOKEN`.
- `ENABLE_AUDIO` (default off): audio transcription sends audio to Google, so it is disabled unless enabled.
- `compose.yaml` (read-only, capabilities dropped, memory/CPU limits) and `compose.dev.yaml`; `.dockerignore` is
  now tracked; PR template and `CODEOWNERS`.
- Frontend split into ES modules (`ui`, `api`, `history`, `preview`, `shortcuts`); `scripts/check_js.sh`.
- Keyboard shortcuts (Ctrl/⌘+Enter convert, Alt+Shift+C copy, Alt+Shift+D download, Esc).
- RTL layout for Arabic (`dir`/`lang` follow the selected language; CSS uses logical properties).
- Accessibility: ARIA tabs with roving tabindex, keyboard-operable drop zone, live regions, visible
  focus, reduced-motion support, `<main>` landmark; axe-core check in e2e (no serious violations).

### Changed
- Dockerfile: venv-based multi-stage build, `PORT`-aware start and health check, `--no-access-log`; no compiler needed.
- `render.yaml`: removed the placeholder `repo`, `runtime: docker`, `LLM_API_KEY` is a dashboard secret.
- README, llms.txt and FAQ no longer claim files are "never written to disk" (large uploads may be buffered in a
  temporary file); docs rewritten (deployment, VPS, architecture, security, testing); old planning notes archived.
- Open Graph banner is a real 1200×630 JPEG (120 KB), icons are properly sized; `<meta keywords>` and stale
  sitemap `lastmod` removed.
- Colour contrast raised to WCAG AA in both themes.
- Markdown preview blocks external images (privacy); only `data:`/`blob:` images are shown.
- CSP `style-src` no longer allows `'unsafe-inline'` (inline `style=` attributes removed).
- History is quota-safe (oldest entries dropped, very large results not stored); URL results are
  named and saved to history.

### Fixed
- OCR badge relied on a field removed from `/api/health`; it now reads `/api/info`.
- Remove buttons are disabled while a conversion is running.

## [0.2.0]

### Security
- Fixed path traversal in the static-file route (arbitrary file read).
- Fixed SSRF in URL conversion (IP/DNS validation, redirect re-validation, response size cap) and in
  the `X-LLM-Base-URL` header (https + provider allowlist).
- Fixed stored XSS in the Markdown preview (vendored `marked` + DOMPurify, no CDN scripts).
- CORS restricted to `ALLOWED_ORIGINS`; security headers; CSP (report-only until `CSP_ENFORCE=true`).
- API keys are kept in `sessionStorage` unless the user opts in to remembering them.
- Error responses no longer expose internal details; unified `{error: {code, message, request_id}}`.

### Changed
- Conversions run in killable worker processes with a hard timeout; the event loop is never blocked.
- Request bodies are capped (`MAX_REQUEST_BYTES`, default 60 MB); `/api/health` is minimal and
  `/api/info` exposes limits. `/docs` is off by default (`EXPOSE_DOCS`).
- Rate limiting honours `TRUSTED_PROXY_HOPS` and counts per file.
- Dependencies are locked with hashes (`backend/requirements*.txt`, regenerate with
  `scripts/compile_requirements.sh`).

### Fixed
- Re-opening a history entry no longer duplicates it.
- ZIP downloads no longer contain duplicate entry names.

### Added
- CI: lint, tests with coverage gate, security scan, Docker smoke test, browser (Playwright) tests.
