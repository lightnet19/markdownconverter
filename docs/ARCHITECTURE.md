# Architecture

Markdown Converter is a FastAPI service wrapped around Microsoft's `markitdown` plus a dependency-free
(vanilla HTML/CSS/ES-module) frontend served by the same process.

```mermaid
graph TD
    B([Browser]) -->|static files| S[StaticFiles mount]
    B -->|/api/convert/*| MW[Middleware chain]
    MW --> R[routers/convert.py]
    R -->|bytes, timeout| P[Worker process pool]
    P --> MID[MarkItDown]
    R -->|URL| G[url_guard: SSRF checks]
    G --> MID
    MID -.optional, user key.-> LLM[LLM provider allowlist]
```

## Layout

```
backend/
  app.py            app factory, middleware order, /metrics, static mount
  config.py         every setting, read from env
  deps.py           MarkItDown init, audio/OCR policy
  worker.py         pebble process pool; hard timeout kills the worker
  errors.py         unified error body + request id
  error_codes.py    stable per-file/URL error codes (translated in the UI as `ferr.<CODE>`)
  ratelimit.py      per-IP limits, proxy-aware client IP
  observability.py  JSON logs, access log, metrics
  routers/convert.py
  security/         url_guard, llm_config, headers (CSP), body_limit
frontend/           index.html, privacy.html, css/, js/ (ES modules), vendor/, fonts/
tests/              unit + integration; tests/e2e = Playwright
```

## Request path

Outermost to innermost: `BodyLimitMiddleware` (413 above `MAX_REQUEST_BYTES`) → request id → access log → security
headers (CSP etc.) → rate limit → route. Unmatched `/api/*` returns a JSON 404; everything else falls to `StaticFiles`
(which rejects path traversal).

## Conversion

1. Each file is read with a size cap (`MAX_FILE_SIZE`).
2. It is sent to a worker process (`CONVERT_WORKERS`, spawn). If it exceeds `CONVERT_TIMEOUT` the process is killed;
   a crashed worker produces a clean per-file error. A semaphore bounds concurrent conversions.
3. PDFs fall back from pdfminer to pdfplumber and pypdfium2 when the primary parser fails.
4. URL conversion downloads through `SafeSession`: scheme/port/IP checks, redirect re-validation, response size cap.
5. Policy in `deps._apply_policy`: the audio converter is removed unless `ENABLE_AUDIO=true`.

## Security controls (summary)

SSRF guard, LLM base-URL allowlist, DOMPurify-sanitised preview that blocks external images, CSP (report-only until
`CSP_ENFORCE=true`), CORS allowlist, no secrets in logs. Details and reporting: [`SECURITY.md`](SECURITY.md).
