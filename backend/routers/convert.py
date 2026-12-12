import asyncio
import io
import logging
import os
import zipfile

from fastapi import APIRouter, File, Header, HTTPException, UploadFile
from fastapi.responses import StreamingResponse
from markitdown import MarkItDown
from pydantic import BaseModel

from .. import config
from ..deps import get_custom_markitdown, get_markitdown, get_ocr_status
from ..security.llm_config import InvalidLLMConfigError, parse_llm_config
from ..security.url_guard import ResponseTooLargeError, UnsafeURLError
from ..utils import (
    MAX_FILE_SIZE,
    MAX_FILES_PER_BATCH,
    REQUEST_TIMEOUT,
    ConversionResult,
    safe_convert,
    sanitize_filename,
    validate_url,
)

log = logging.getLogger("markitdown")

router = APIRouter()

# Limit concurrent conversions so heavy parsing cannot starve the server.
CONVERT_SEMAPHORE = asyncio.Semaphore(int(os.getenv("CONVERT_CONCURRENCY", "2")))


def _select_converter(api_key: str | None, base_url: str | None, model: str | None) -> MarkItDown:
    """Return the shared converter, or a per-request one for a validated user LLM key."""
    if not api_key:
        return get_markitdown()
    try:
        cfg = parse_llm_config(api_key, base_url, model)
    except InvalidLLMConfigError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return get_custom_markitdown(cfg)


# ---------------------------------------------------------------------------
# POST /api/convert/file
# ---------------------------------------------------------------------------
@router.post("/convert/file")
async def convert_file(
    files: list[UploadFile] = File(...),
    x_llm_api_key: str | None = Header(None),
    x_llm_base_url: str | None = Header(None),
    x_llm_model: str | None = Header(None),
):
    """Upload one or more files and convert each to Markdown."""
    # Validate batch size
    if len(files) > MAX_FILES_PER_BATCH:
        raise HTTPException(
            status_code=422,
            detail=f"Maximum {MAX_FILES_PER_BATCH} files per batch",
        )

    md = _select_converter(x_llm_api_key, x_llm_base_url, x_llm_model)

    results: list[ConversionResult] = []

    for file in files:
        filename = sanitize_filename(file.filename or "unnamed")

        # Read file content
        content = await file.read()

        # Validate file size
        if len(content) > MAX_FILE_SIZE:
            results.append(
                {
                    "filename": filename,
                    "markdown": None,
                    "title": None,
                    "error": f"File too large (max {MAX_FILE_SIZE // (1024 * 1024)}MB)",
                }
            )
            continue

        # Convert
        async with CONVERT_SEMAPHORE:
            result = await asyncio.to_thread(safe_convert, md, content, filename)
        results.append(result)

    return results


# ---------------------------------------------------------------------------
# Request model for URL conversion
# ---------------------------------------------------------------------------
class UrlRequest(BaseModel):
    url: str


# ---------------------------------------------------------------------------
# POST /api/convert/url
# ---------------------------------------------------------------------------
@router.post("/convert/url")
async def convert_url(
    request: UrlRequest,
    x_llm_api_key: str | None = Header(None),
    x_llm_base_url: str | None = Header(None),
    x_llm_model: str | None = Header(None),
):
    """Fetch a URL and convert its content to Markdown."""
    try:
        url = validate_url(request.url)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e

    md = _select_converter(x_llm_api_key, x_llm_base_url, x_llm_model)

    try:
        # Run convert_uri with a timeout to prevent hanging on slow URLs
        async with CONVERT_SEMAPHORE:
            result = await asyncio.wait_for(
                asyncio.to_thread(md.convert_uri, url),
                timeout=REQUEST_TIMEOUT,
            )
        return {
            "url": url,
            "markdown": result.markdown,
            "title": result.title,
            "error": None,
        }
    except TimeoutError:
        return {
            "url": url,
            "markdown": None,
            "title": None,
            "error": f"Request timed out after {REQUEST_TIMEOUT}s",
        }
    except (UnsafeURLError, ResponseTooLargeError) as e:
        return {"url": url, "markdown": None, "title": None, "error": str(e)}
    except Exception:
        # Details go to the log only: raw network errors would let callers probe internal hosts.
        log.exception("URL conversion failed for %s", url)
        return {
            "url": url,
            "markdown": None,
            "title": None,
            "error": "Could not fetch or convert this URL",
        }


# ---------------------------------------------------------------------------
# Request/Response models for ZIP download
# ---------------------------------------------------------------------------
class DownloadZipItem(BaseModel):
    filename: str
    markdown: str


class DownloadZipRequest(BaseModel):
    files: list[DownloadZipItem]


# ---------------------------------------------------------------------------
# POST /api/convert/download-zip
# ---------------------------------------------------------------------------
@router.post("/convert/download-zip")
async def convert_download_zip(request: DownloadZipRequest):
    """Download multiple converted files as a single ZIP archive."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for item in request.files:
            safe_name = sanitize_filename(item.filename)
            md_name = safe_name.rsplit(".", 1)[0] + ".md" if "." in safe_name else safe_name + ".md"
            zf.writestr(md_name, item.markdown)

    buf.seek(0)
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=converted_files.zip"},
    )


# ---------------------------------------------------------------------------
# GET /api/health
# ---------------------------------------------------------------------------
@router.get("/health")
async def health():
    """Liveness check. Intentionally minimal."""
    return {"status": "ok"}


# ---------------------------------------------------------------------------
# GET /api/info
# ---------------------------------------------------------------------------
@router.get("/info")
async def info():
    """Public capabilities and limits (no internal details)."""
    return {
        "version": config.APP_VERSION,
        "limits": {
            "max_file_size": MAX_FILE_SIZE,
            "max_files_per_batch": MAX_FILES_PER_BATCH,
        },
        "ocr": {"server_enabled": get_ocr_status()["enabled"]},
    }
