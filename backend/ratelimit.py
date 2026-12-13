"""In-memory sliding-window rate limiter, proxy-aware.

State is per process: with several workers/instances each keeps its own counters.
"""

import logging
import os
import time
from collections import defaultdict
from collections.abc import Awaitable, Callable

from fastapi import HTTPException, Request, Response

from . import config
from .errors import error_response

log = logging.getLogger("markitdown")

RATE_LIMIT_WINDOW = int(os.getenv("RATE_LIMIT_WINDOW", "60"))  # seconds
RATE_LIMIT_FILE = int(os.getenv("RATE_LIMIT_FILE", "30"))  # requests / window
RATE_LIMIT_URL = int(os.getenv("RATE_LIMIT_URL", "10"))
RATE_LIMIT_ZIP = int(os.getenv("RATE_LIMIT_ZIP", "20"))

ENDPOINT_LIMITS: dict[str, int] = {
    "/api/convert/file": RATE_LIMIT_FILE,
    "/api/convert/url": RATE_LIMIT_URL,
    "/api/convert/download-zip": RATE_LIMIT_ZIP,
}

# Mutated in place, never rebound, so other modules/tests can hold a reference.
request_log: dict[tuple[str, str], list[float]] = defaultdict(list)

_PURGE_EVERY = 500
_calls = 0


def client_ip(request: Request) -> str:
    """Client address, honouring X-Forwarded-For only for the configured number of trusted hops.

    Each trusted proxy appends the address it saw, so the entry `hops` places from the right is
    the real client; anything further left is attacker-controlled and ignored.
    """
    hops = config.TRUSTED_PROXY_HOPS
    if hops > 0:
        parts = [
            p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()
        ]
        if len(parts) >= hops:
            return parts[-hops]
    return request.client.host if request.client else "unknown"


def _purge(now: float) -> None:
    cutoff = now - RATE_LIMIT_WINDOW
    for key in list(request_log):
        recent = [t for t in request_log[key] if t > cutoff]
        if recent:
            request_log[key] = recent
        else:
            del request_log[key]


def _hit(key: tuple[str, str], limit: int, weight: int = 1) -> bool:
    """Record `weight` events; return False (and record nothing) if the limit would be exceeded."""
    global _calls
    now = time.time()
    _calls += 1
    if _calls % _PURGE_EVERY == 0:
        _purge(now)
    recent = [t for t in request_log[key] if t > now - RATE_LIMIT_WINDOW]
    if len(recent) + weight > limit:
        request_log[key] = recent
        return False
    recent.extend([now] * weight)
    request_log[key] = recent
    return True


async def rate_limit_middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    path = request.url.path
    if path not in ENDPOINT_LIMITS:
        return await call_next(request)

    ip = client_ip(request)
    limit = ENDPOINT_LIMITS[path]
    if not _hit((ip, path), limit):
        log.warning("Rate limit exceeded for %s on %s", ip, path)
        return error_response(
            429,
            "RATE_LIMITED",
            f"Rate limit exceeded. Max {limit} requests per {RATE_LIMIT_WINDOW}s on {path}.",
            headers={"Retry-After": str(RATE_LIMIT_WINDOW)},
        )
    return await call_next(request)


def consume_file_quota(request: Request, n_files: int) -> None:
    """Charge `n_files` against the per-IP file quota (a batch of 10 costs 10)."""
    if not _hit((client_ip(request), "files"), config.RATE_LIMIT_FILES, weight=n_files):
        raise HTTPException(
            status_code=429,
            detail=f"File quota exceeded. Max {config.RATE_LIMIT_FILES} files per "
            f"{RATE_LIMIT_WINDOW}s.",
            headers={"Retry-After": str(RATE_LIMIT_WINDOW)},
        )
