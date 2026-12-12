"""Runtime configuration read from environment variables."""

import os


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _list(name: str, default: str) -> list[str]:
    return [v.strip() for v in os.getenv(name, default).split(",") if v.strip()]


APP_VERSION = "0.1.1"

# Comma-separated list of origins allowed for cross-origin API calls.
# Same-origin requests (the bundled frontend) do not need CORS at all.
ALLOWED_ORIGINS = _list("ALLOWED_ORIGINS", "https://markitdown.my.id")

# Interactive API docs (/docs, /openapi.json) are off by default.
EXPOSE_DOCS = _bool("EXPOSE_DOCS", False)

# Content-Security-Policy: enforce, or report-only while rolling out.
CSP_ENFORCE = _bool("CSP_ENFORCE", False)

# Send Strict-Transport-Security (enable only once HTTPS is served for the domain).
ENABLE_HSTS = _bool("ENABLE_HSTS", False)

# Cap on bytes downloaded when converting a URL.
MAX_URL_RESPONSE_BYTES = int(os.getenv("MAX_URL_RESPONSE_BYTES", str(10 * 1024 * 1024)))
