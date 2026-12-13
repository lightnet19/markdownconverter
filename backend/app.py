import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .deps import init_markitdown
from .errors import error_response, register_error_handlers, request_id_middleware
from .observability import (
    access_log_middleware,
    configure_logging,
    metrics_authorized,
    render_metrics,
)
from .ratelimit import rate_limit_middleware, request_log
from .routers import convert
from .security.body_limit import BodyLimitMiddleware
from .security.headers import security_headers_middleware
from .worker import shutdown_pool

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
configure_logging()
log = logging.getLogger("markitdown")


# Re-exported for tests and tooling that inspect limiter state.
_request_log = request_log


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_markitdown()
    log.info("MarkItDown app started")
    yield
    shutdown_pool()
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
app.middleware("http")(access_log_middleware)
app.middleware("http")(request_id_middleware)
app.add_middleware(BodyLimitMiddleware)

register_error_handlers(app)

# Register API routers FIRST (before static mount to avoid conflicts)
app.include_router(convert.router, prefix="/api")


@app.get("/metrics", include_in_schema=False)
async def metrics(request: Request):
    """Prometheus text metrics. 404 unless METRICS_TOKEN is set and supplied as a bearer token."""
    if not metrics_authorized(request):
        return error_response(404, "NOT_FOUND", "Not found")
    return PlainTextResponse(render_metrics(), media_type="text/plain; version=0.0.4")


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
