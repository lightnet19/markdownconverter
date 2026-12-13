"""Runtime configuration read from environment variables."""

import os

from . import __version__


def _bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def _list(name: str, default: str) -> list[str]:
    return [v.strip() for v in os.getenv(name, default).split(",") if v.strip()]


APP_VERSION = __version__  # single source of truth: backend/__init__.py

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

# --- Upload / request limits (F2-02) ---
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", str(50 * 1024 * 1024)))
MAX_FILES_PER_BATCH = int(os.getenv("MAX_FILES_PER_BATCH", "10"))
# Hard cap on the whole HTTP request body (all files in a batch + multipart overhead).
MAX_REQUEST_BYTES = int(os.getenv("MAX_REQUEST_BYTES", str(60 * 1024 * 1024)))
MAX_ZIP_ITEMS = int(os.getenv("MAX_ZIP_ITEMS", "50"))
MAX_ZIP_TOTAL_CHARS = int(os.getenv("MAX_ZIP_TOTAL_CHARS", str(20_000_000)))
MAX_PDF_PAGES = int(os.getenv("MAX_PDF_PAGES", "300"))

# Audio transcription sends the audio to a third-party speech service (Google Web Speech API via
# the `SpeechRecognition` library), which contradicts "files stay on the server". Off by default.
ENABLE_AUDIO = _bool("ENABLE_AUDIO", False)

# --- Conversion workers (F2-01) ---
# "process": isolated worker processes, killed on timeout. "thread": in-process (tests, tiny hosts).
CONVERT_MODE = os.getenv("CONVERT_MODE", "process").strip().lower()
CONVERT_WORKERS = int(os.getenv("CONVERT_WORKERS", "2"))
CONVERT_TIMEOUT = int(os.getenv("CONVERT_TIMEOUT", "60"))  # seconds per file
CONVERT_MAX_TASKS_PER_WORKER = int(os.getenv("CONVERT_MAX_TASKS_PER_WORKER", "50"))

# --- Observability (F5-05) ---
LOG_FORMAT = os.getenv("LOG_FORMAT", "json").strip().lower()  # "json" or "text"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").strip().upper()
# /metrics is disabled (404) unless a bearer token is configured.
METRICS_TOKEN = os.getenv("METRICS_TOKEN", "").strip()

# --- Rate limiting (F2-04) ---
# Number of trusted reverse proxies in front of the app (Render = 1). 0 = ignore X-Forwarded-For.
TRUSTED_PROXY_HOPS = int(os.getenv("TRUSTED_PROXY_HOPS", "0"))
RATE_LIMIT_FILES = int(os.getenv("RATE_LIMIT_FILES", "60"))  # files / window / IP
