# Deployment

## 1. Render (production: markitdown.my.id)

Render builds the [`Dockerfile`](../Dockerfile) from the Blueprint [`render.yaml`](../render.yaml) and deploys
branch **`main`** automatically (`autoDeploy: true`). Other branches are not deployed.

1. Render dashboard → *New* → *Blueprint* → pick this repository (or, for the existing service, check
   *Settings → Build & Deploy* matches `render.yaml`).
2. `plan` and `region` are deliberately absent from `render.yaml`. Keep the values of the existing service
   (or choose them when creating one) so applying the Blueprint cannot change billing.
3. Set secrets in the dashboard (they use `sync: false`): `LLM_API_KEY` (only if server-side OCR is wanted) and
   `METRICS_TOKEN` (only if `/metrics` should be scraped).
4. Custom domain `markitdown.my.id`: add it under *Settings → Custom Domains* and create the DNS records Render shows.
5. Health check path: `/api/health`.

Settings that matter on Render:

| Variable | Value | Why |
|---|---|---|
| `TRUSTED_PROXY_HOPS` | `1` (`2` if Cloudflare is also in front) | Rate limiting uses the real client IP |
| `CONVERT_WORKERS` | `1` on small plans | Each worker process uses about 170 MB RAM |
| `ALLOWED_ORIGINS` | `https://markitdown.my.id` | CORS allowlist |
| `CSP_ENFORCE` | `false` first, then `true` | Roll out CSP in report-only mode, check the browser console, then enforce |
| `ENABLE_HSTS` | `true` once HTTPS works | |

After the first deploy that contains the SEC-01/SEC-02 fixes, also follow
[`RUNBOOK_ROTASI_SECRET_DAN_LOG.md`](RUNBOOK_ROTASI_SECRET_DAN_LOG.md) (secret rotation and log review).

### Post-deploy smoke test

After every deployment (and only once the new version is live), run from the repository root:

```bash
bash scripts/smoke_security.sh https://markitdown.my.id
```

It needs `bash` and `curl` (Linux, macOS, WSL, or Git Bash on Windows). Each check prints `PASS` or `FAIL`; the exit code
is 1 if anything failed (check with `echo $?`). All lines must be `PASS`. A `FAIL` on a traversal or SSRF line means the
old, vulnerable version is still serving traffic (the deploy has not finished or the wrong branch was deployed).
A `FAIL ... (no response from server)` means the request never got an answer (wrong URL, network or DNS problem): that proves
nothing about security, fix the connection and run it again. A `WARN` means an edge WAF (Cloudflare) blocked that probe
before it reached the app: the request was refused, but the app's own rejection of that input was not verified against
your host (CI and local runs cover it). Exit code stays 0 with only `WARN` lines.
If you run it twice in a row, wait 60 seconds in between: it sends 9 URL-conversion requests and the default limit is
10 per minute (a `got 429` FAIL is rate limiting, not a security problem). The public-URL check waits up to 90 s (the first conversion after a deploy starts the workers and can take ~35 s on a small
plan); `SMOKE_URL_TIMEOUT=<seconds>` changes that. Set `SMOKE_PUBLIC_URL=0` to skip the one check
that fetches `https://example.com` (needs outbound internet from the server).
Do not run it against a version that predates the security fixes: its SSRF probes would make that server request
internal addresses. To try it locally first: `docker compose up -d`, then `bash scripts/smoke_security.sh http://127.0.0.1:8000`.

## 2. Docker / Compose

```bash
docker compose up --build -d                                      # production-like
docker compose -f compose.yaml -f compose.dev.yaml up --build     # development (reload)
```

`compose.yaml` runs the container read-only with a tmpfs `/tmp`, dropped capabilities, `no-new-privileges`, 1 GB memory
and 2 CPUs. Secrets (`LLM_API_KEY`) go in an env file passed with `--env-file`, never in the compose file.
Build with OCR dependencies: `INSTALL_OCR: "true"` (build arg).

## 3. Other hosts

See [`DEPLOYMENT_VPS.md`](DEPLOYMENT_VPS.md).
