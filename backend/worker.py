"""Conversion workers.

Heavy parsing runs outside the event loop. In "process" mode each task executes in a pooled
worker process; a task that exceeds its timeout is killed and the worker replaced, which
`asyncio.to_thread` can never do. "thread" mode keeps everything in-process (tests, tiny hosts).
"""

import asyncio
import logging
import multiprocessing
from collections.abc import Callable
from typing import Any

from pebble import ProcessPool

from . import config
from .deps import get_custom_markitdown, get_markitdown, init_markitdown
from .security.llm_config import LLMConfig
from .security.url_guard import ResponseTooLargeError, UnsafeURLError
from .utils import ConversionResult, error_fields, safe_convert

log = logging.getLogger("markitdown")

_pool: ProcessPool | None = None


def _init_worker() -> None:
    init_markitdown()


def get_pool() -> ProcessPool:
    global _pool
    if _pool is None:
        _pool = ProcessPool(
            max_workers=config.CONVERT_WORKERS,
            max_tasks=config.CONVERT_MAX_TASKS_PER_WORKER,
            initializer=_init_worker,
            context=multiprocessing.get_context("spawn"),
        )
        log.info("Started %d conversion worker process(es)", config.CONVERT_WORKERS)
    return _pool


def shutdown_pool() -> None:
    global _pool
    if _pool is not None:
        _pool.stop()
        _pool.join(timeout=10)
        _pool = None


class ConversionTimeoutError(Exception):
    pass


class WorkerCrashedError(Exception):
    pass


async def run_in_worker(fn: Callable[..., Any], *args: Any, timeout: float) -> Any:
    """Run fn(*args) with a hard timeout. fn and args must be picklable in process mode."""
    if config.CONVERT_MODE == "thread":
        try:
            return await asyncio.wait_for(asyncio.to_thread(fn, *args), timeout=timeout)
        except TimeoutError as e:
            raise ConversionTimeoutError from e

    future = get_pool().schedule(fn, args=args, timeout=timeout)
    try:
        return await asyncio.wrap_future(future)
    except TimeoutError as e:
        raise ConversionTimeoutError from e
    except Exception as e:
        # pebble.ProcessExpired: worker died (OOM-killed, segfault in a native parser, ...)
        if type(e).__name__ == "ProcessExpired":
            raise WorkerCrashedError from e
        raise


# ---------------------------------------------------------------------------
# Tasks (module-level so they can be pickled)
# ---------------------------------------------------------------------------
def convert_file_task(content: bytes, filename: str, llm: LLMConfig | None) -> ConversionResult:
    md = get_custom_markitdown(llm) if llm else get_markitdown()
    return safe_convert(md, content, filename)


def convert_url_task(url: str, llm: LLMConfig | None) -> dict[str, Any]:
    md = get_custom_markitdown(llm) if llm else get_markitdown()
    try:
        result = md.convert_uri(url)
        return {"url": url, "markdown": result.markdown, "title": result.title, "error": None}
    except (UnsafeURLError, ResponseTooLargeError) as e:
        return {
            "url": url,
            "markdown": None,
            "title": None,
            **error_fields(e.code, str(e), **getattr(e, "params", {})),
        }
    except Exception:
        # Details go to the log only: raw network errors would let callers probe internal hosts.
        log.exception("URL conversion failed for %s", url)
        return {
            "url": url,
            "markdown": None,
            "title": None,
            **error_fields("URL_FAILED", "Could not fetch or convert this URL"),
        }
