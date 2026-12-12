import logging
import os
import time
from collections import defaultdict
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from markitdown import FileConversionException, UnsupportedFormatException

from .deps import init_markitdown
from .routers import convert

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
        return JSONResponse(
            status_code=429,
            content={
                "error": f"Rate limit exceeded. Max {limit} requests per {RATE_LIMIT_WINDOW}s on {path}."
            },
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
    version="0.1.0",
    lifespan=lifespan,
)

# CORS — allow all origins for public MVP
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting middleware
app.middleware("http")(rate_limit_middleware)

# Register API routers FIRST (before static mount to avoid conflicts)
app.include_router(convert.router, prefix="/api")


# Unknown API routes must return a JSON 404, never the SPA fallback.
@app.api_route(
    "/api/{rest:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    include_in_schema=False,
)
async def api_not_found(rest: str):
    return JSONResponse(
        status_code=404,
        content={"error": {"code": "NOT_FOUND", "message": "Endpoint not found"}},
    )


# Serve frontend last. StaticFiles rejects any path that escapes the directory,
# and also serves robots.txt, sitemap.xml, llms.txt, ai.txt with proper MIME types.
FRONTEND_DIR = (Path(__file__).resolve().parent.parent / "frontend").resolve()
if FRONTEND_DIR.is_dir():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")


# ---------------------------------------------------------------------------
# Global exception handlers
# ---------------------------------------------------------------------------
@app.exception_handler(UnsupportedFormatException)
async def unsupported_format_handler(request: Request, exc: UnsupportedFormatException):
    return JSONResponse(
        status_code=422,
        content={"error": str(exc)},
    )


@app.exception_handler(FileConversionException)
async def file_conversion_handler(request: Request, exc: FileConversionException):
    return JSONResponse(
        status_code=422,
        content={"error": str(exc)},
    )


@app.exception_handler(Exception)
async def generic_error_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": f"Internal server error: {str(exc)}"},
    )
