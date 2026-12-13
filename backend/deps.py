"""
Dependency resolution: MarkItDown singleton accessible by all modules.
Also handles optional OCR plugin initialization via LLM vision.
"""

import hashlib
import importlib.util
import logging
import os
import threading
import time
from collections import OrderedDict
from typing import Any

from markitdown import ArchiveLimits, MarkItDown, PdfLimits

from . import config
from .security.llm_config import LLMConfig
from .security.url_guard import SafeSession

log = logging.getLogger("markitdown")

_md: MarkItDown | None = None
_ocr_enabled: bool = False
_ocr_model: str | None = None


def _limits() -> dict[str, Any]:
    """Explicit resource limits for archive/PDF parsing."""
    return {
        "archive_limits": ArchiveLimits(max_member_bytes=16 << 20, max_total_bytes=64 << 20),
        "pdf_limits": PdfLimits(max_input_bytes=config.MAX_FILE_SIZE, max_total_chars=2_000_000),
    }


def ocr_available() -> bool:
    """True when the optional OCR dependencies are installed."""
    return importlib.util.find_spec("openai") is not None


def _apply_policy(md: MarkItDown) -> MarkItDown:
    """Remove converters that would send data to third parties unless explicitly enabled."""
    if not config.ENABLE_AUDIO:
        before = len(md._converters)
        md._converters = [
            c for c in md._converters if type(c.converter).__name__ != "AudioConverter"
        ]
        if len(md._converters) != before:
            log.info("Audio transcription disabled (set ENABLE_AUDIO=true to enable)")
    return md


def init_markitdown() -> MarkItDown:
    global _md, _ocr_enabled, _ocr_model
    if _md is not None:
        return _md

    log.info("Initializing MarkItDown ...")
    kwargs: dict[str, Any] = {"requests_session": SafeSession(), **_limits()}

    # Check for OCR support
    ocr_enabled = os.getenv("OCR_ENABLED", "").strip().lower() in ("1", "true", "yes")
    llm_api_key = os.getenv("LLM_API_KEY", "").strip()
    llm_model = os.getenv("LLM_MODEL", "gpt-4o").strip()
    llm_base_url = os.getenv("LLM_BASE_URL", "").strip()

    if ocr_enabled and llm_api_key:
        try:
            # Import OCR dependencies
            from openai import OpenAI

            if llm_base_url:
                llm_client = OpenAI(api_key=llm_api_key, base_url=llm_base_url)
            else:
                llm_client = OpenAI(api_key=llm_api_key)
            kwargs["enable_plugins"] = True
            kwargs["llm_client"] = llm_client
            kwargs["llm_model"] = llm_model
            _ocr_enabled = True
            _ocr_model = llm_model
            log.info("OCR enabled — using LLM model: %s", llm_model)
        except ImportError as e:
            log.warning(
                "OCR enabled but dependencies missing: %s. "
                "Install: pip install -r backend/requirements-ocr.txt",
                e,
            )
        except Exception as e:
            log.warning("OCR initialization failed: %s", e)
    elif ocr_enabled and not llm_api_key:
        log.warning("OCR_ENABLED=true but LLM_API_KEY not set — OCR disabled")

    _md = _apply_policy(MarkItDown(**kwargs))
    converter_count = len(_md._converters)
    if _ocr_enabled:
        log.info(
            "MarkItDown ready (%d converters — OCR-enhanced converters active)",
            converter_count,
        )
    else:
        log.info("MarkItDown ready (%d converters)", converter_count)
    return _md


def get_markitdown() -> MarkItDown:
    return _md if _md is not None else init_markitdown()


_custom_cache: OrderedDict[str, tuple[float, MarkItDown]] = OrderedDict()
_custom_lock = threading.Lock()
_CUSTOM_CACHE_SIZE = 16
_CUSTOM_CACHE_TTL = 600  # seconds


def get_custom_markitdown(cfg: LLMConfig) -> MarkItDown:
    """MarkItDown bound to a validated user LLM config. Cached briefly per (key, url, model)."""
    cache_key = hashlib.sha256(f"{cfg.api_key}\0{cfg.base_url}\0{cfg.model}".encode()).hexdigest()
    now = time.monotonic()
    with _custom_lock:
        hit = _custom_cache.get(cache_key)
        if hit and now - hit[0] < _CUSTOM_CACHE_TTL:
            _custom_cache.move_to_end(cache_key)
            return hit[1]

    kwargs: dict[str, Any] = {"requests_session": SafeSession(), **_limits()}
    try:
        import httpx
        from openai import OpenAI

        client_kwargs: dict[str, Any] = {
            "api_key": cfg.api_key,
            "timeout": 60,
            "max_retries": 1,
            # Never follow redirects: they could bypass the base-URL allowlist.
            "http_client": httpx.Client(follow_redirects=False, timeout=60),
        }
        if cfg.base_url:
            client_kwargs["base_url"] = cfg.base_url
        kwargs["enable_plugins"] = True
        kwargs["llm_client"] = OpenAI(**client_kwargs)
        kwargs["llm_model"] = cfg.model
        log.info("Created custom MarkItDown instance for model: %s", cfg.model)
    except Exception as e:
        log.warning("Failed to initialize custom MarkItDown instance: %s", type(e).__name__)

    md = _apply_policy(MarkItDown(**kwargs))
    with _custom_lock:
        _custom_cache[cache_key] = (now, md)
        while len(_custom_cache) > _CUSTOM_CACHE_SIZE:
            _custom_cache.popitem(last=False)
    return md


def get_ocr_status() -> dict:
    """Return current OCR status for health endpoint."""
    return {
        "enabled": _ocr_enabled,
        "model": _ocr_model,
    }
