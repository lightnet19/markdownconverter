"""Structured JSON logging, access log and a tiny Prometheus-style /metrics endpoint.

Privacy: logs never contain document content, uploaded file names, query strings, client IP
addresses or X-LLM-* headers. Only method, route, status, duration, size and the request id.
"""

import hmac
import json
import logging
import threading
import time
from collections import defaultdict
from collections.abc import Awaitable, Callable

from fastapi import Request, Response

from . import config
from .errors import request_id_var

_STD_ATTRS = set(logging.makeLogRecord({}).__dict__) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, object] = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(record.created))
            + f".{int(record.msecs):03d}Z",
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
            "request_id": request_id_var.get(),
        }
        for key, value in record.__dict__.items():
            if key not in _STD_ATTRS and not key.startswith("_"):
                payload[key] = value
        if record.exc_info:
            # Exception type only: messages can embed user data.
            payload["exc_type"] = record.exc_info[0].__name__ if record.exc_info[0] else None
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging() -> None:
    handler = logging.StreamHandler()
    if config.LOG_FORMAT == "json":
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%Y-%m-%d %H:%M:%S")
        )
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(config.LOG_LEVEL)
    # uvicorn's own access log prints client IPs and query strings; ours (below) does not.
    logging.getLogger("uvicorn.access").disabled = True
    for noisy in ("httpx", "httpcore"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


access_log = logging.getLogger("markitdown.access")

# ---------------------------------------------------------------- metrics
_lock = threading.Lock()
_requests: dict[tuple[str, int], int] = defaultdict(int)
_dur_sum: dict[str, float] = defaultdict(float)
_dur_count: dict[str, int] = defaultdict(int)


def record(route: str, status: int, seconds: float) -> None:
    with _lock:
        _requests[(route, status)] += 1
        _dur_sum[route] += seconds
        _dur_count[route] += 1


def reset_metrics() -> None:
    with _lock:
        _requests.clear()
        _dur_sum.clear()
        _dur_count.clear()


def render_metrics() -> str:
    lines = [
        "# HELP markitdown_http_requests_total HTTP requests by route template and status.",
        "# TYPE markitdown_http_requests_total counter",
    ]
    with _lock:
        for (route, status), n in sorted(_requests.items()):
            lines.append(f'markitdown_http_requests_total{{route="{route}",status="{status}"}} {n}')
        lines += [
            "# HELP markitdown_http_request_duration_seconds Request duration.",
            "# TYPE markitdown_http_request_duration_seconds summary",
        ]
        for route in sorted(_dur_count):
            lines.append(
                f'markitdown_http_request_duration_seconds_sum{{route="{route}"}} '
                f"{_dur_sum[route]:.6f}"
            )
            lines.append(
                f'markitdown_http_request_duration_seconds_count{{route="{route}"}} '
                f"{_dur_count[route]}"
            )
    return "\n".join(lines) + "\n"


def metrics_authorized(request: Request) -> bool:
    token = config.METRICS_TOKEN
    if not token:
        return False
    supplied = request.headers.get("authorization", "")
    return hmac.compare_digest(supplied, f"Bearer {token}")


def _route_label(request: Request) -> str:
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    if path:
        # Templated routes (the /api/* catch-all) keep their template so arbitrary request paths
        # cannot create unbounded metric labels; fixed routes use the full request path.
        return str(path) if "{" in str(path) else request.url.path
    return "static" if request.method in ("GET", "HEAD") else "unmatched"


async def access_log_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    start = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        seconds = time.perf_counter() - start
        route = _route_label(request)
        record(route, status, seconds)
        if request.url.path != "/api/health":  # keep health-check noise out of the logs
            access_log.info(
                "request",
                extra={
                    "method": request.method,
                    "route": route,
                    "status": status,
                    "duration_ms": round(seconds * 1000, 1),
                    "size_bytes": int(request.headers.get("content-length") or 0),
                },
            )
