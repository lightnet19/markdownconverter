import logging
import os
import time
from collections import defaultdict
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import config
from .deps import init_markitdown
from .errors import error_response, register_error_handlers, request_id_middleware
from .routers import convert
from .security.headers import security_headers_middleware

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("markitdown")


# ---------------------------------------------------------------------------
# In-memory rate limiter (simple sliding window per endpoint)
# ---------------------------------------------------------------------------
RATE_LIMIT_WINDOW = int(os.getenv("RATE_LIMIT_WINDOW", "60"))  # seconds
RATE_LIMIT_FILE = int(os.getenv("RATE_LIMIT_FILE", "30"))  # req / window
RATE_LIMIT_URL = int(os.getenv("RATE_LIMIT_URL", "10"))  # req / window
RATE_LIMIT_ZIP = int(os.getenv("RATE_LIMIT_ZIP", "20"))  # req / window

_ENDPOINT_LIMITS: dict[str, int] = {
    "/api/convert/file": RATE_LIMIT_FILE,
    "/api/convert/url": RATE_LIMIT_URL,
    "/api/convert/download-zip": RATE_LIMIT_ZIP,
}

_request_log: dict[tuple[str, str], list[float]] = defaultdict(list)


async def rate_limit_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    path = request.url.path

    # Skip static files, health check, and paths not in mapping
    if path.startswith("/static") or path == "/api/health" or path not in _ENDPOINT_LIMITS:
        return await call_next(request)

    client_ip = request.client.host if request.client else "unknown"
    limit = _ENDPOINT_LIMITS[path]
    key = (client_ip, path)

    now = time.time()
    window_start = now - RATE_LIMIT_WINDOW

    # Clean old entries
    _request_log[key] = [t for t in _request_log[key] if t > window_start]

    if len(_request_log[key]) >= limit:
        log.warning("Rate limit exceeded for %s on %s", client_ip, path)
        return error_response(
            429,
            "RATE_LIMITED",
            f"Rate limit exceeded. Max {limit} requests per {RATE_LIMIT_WINDOW}s on {path}.",
            headers={"Retry-After": str(RATE_LIMIT_WINDOW)},
        )

    _request_log[key].append(now)
    return await call_next(request)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_markitdown()
    log.info("MarkItDown app started")
    yield
    log.info("MarkItDown app shutting down")


# ---------------------------------------------------------------------------
# FastAPI application
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Markdown Converter",
    description="Convert documents (PDF, DOCX, PPTX, XLSX, HTML, …) to Markdown.",
    version=config.APP_VERSION,
    lifespan=lifespan,
    docs_url="/docs" if config.EXPOSE_DOCS else None,
    redoc_url=None,
    openapi_url="/openapi.json" if config.EXPOSE_DOCS else None,
)

# CORS — the bundled frontend is same-origin; only explicit origins may call the API cross-origin.
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-LLM-API-Key", "X-LLM-Base-URL", "X-LLM-Model"],
    max_age=600,
)

# Rate limiting, request IDs and security headers (outermost middleware is added last)
app.middleware("http")(rate_limit_middleware)
app.middleware("http")(security_headers_middleware)
app.middleware("http")(request_id_middleware)

register_error_handlers(app)

# Register API routers FIRST (before static mount to avoid conflicts)
app.include_router(convert.router, prefix="/api")


# Unknown API routes must return a JSON 404, never the SPA fallback.
@app.api_route(
    "/api/{rest:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    include_in_schema=False,
)
async def api_not_found(rest: str):
    return error_response(404, "NOT_FOUND", "Endpoint not found")


# Serve frontend last. StaticFiles rejects any path that escapes the directory,
# and also serves robots.txt, sitemap.xml, llms.txt, ai.txt with proper MIME types.
FRONTEND_DIR = (Path(__file__).resolve().parent.parent / "frontend").resolve()
if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
