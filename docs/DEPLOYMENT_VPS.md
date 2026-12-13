# Self-hosting on a VPS

Run the container behind a TLS-terminating reverse proxy. Do not expose uvicorn directly.

## 1. Container

```bash
git clone https://github.com/lightnet19/markdownconverter.git && cd markdownconverter
docker compose up --build -d
```

Set (in `compose.yaml` or an env file): `TRUSTED_PROXY_HOPS=1` (one proxy in front), `ALLOWED_ORIGINS=https://your.domain`,
`ENABLE_HSTS=true` once HTTPS works.

## 2. Reverse proxy

**Caddy** (automatic TLS):

```caddyfile
your.domain {
    request_body { max_size 60MB }
    reverse_proxy 127.0.0.1:8000
}
```

**Nginx**:

```nginx
server {
    listen 443 ssl http2;
    server_name your.domain;
    client_max_body_size 60m;          # keep >= MAX_REQUEST_BYTES
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $remote_addr;   # overwrite, never append client-supplied values
        proxy_read_timeout 90s;        # > CONVERT_TIMEOUT
    }
}
```

Overwriting `X-Forwarded-For` matters: the rate limiter trusts exactly `TRUSTED_PROXY_HOPS` entries from the right.

## 3. Egress firewall (defence in depth for URL conversion)

The app refuses private/internal destinations and pins each connection to the address it validated (so DNS rebinding
does not work), but block them at the network layer too, so a future validator bug cannot reach internal services.
Note: URL fetching ignores `HTTP_PROXY`/`HTTPS_PROXY` (it must connect to the validated address itself), so an egress
HTTP proxy cannot be used for URL conversion; use firewall rules instead. With `ufw`/nftables, deny outbound traffic from the container
network to `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.0.0/16` (cloud metadata) and `127.0.0.0/8` (except
what the host needs), or run the container in a network without access to them.

## 4. systemd (without Docker)

Use Python 3.12 and the hash-locked requirements:

```ini
[Service]
User=markitdown
WorkingDirectory=/opt/markdownconverter
Environment=TRUSTED_PROXY_HOPS=1 PORT=8000
ExecStart=/opt/venv/bin/uvicorn backend.app:app --host 127.0.0.1 --port 8000 --no-access-log --timeout-keep-alive 5
Restart=on-failure
NoNewPrivileges=true
ProtectSystem=strict
PrivateTmp=true
```

## 5. Operations

- Logs are JSON on stdout (`LOG_FORMAT=json`); they hold no document content, file names or IP addresses.
- `/metrics` is off unless `METRICS_TOKEN` is set; scrape it with `Authorization: Bearer <token>` from inside your network only.
- Update by rebuilding the image; Dependabot PRs keep dependencies current.
