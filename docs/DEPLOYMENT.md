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

After every deployment run `scripts/smoke_security.sh https://markitdown.my.id`.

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
