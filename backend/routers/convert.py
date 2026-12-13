import asyncio
import io
import logging
import zipfile

from fastapi import APIRouter, File, Header, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from .. import config
from ..deps import get_ocr_status, ocr_available
from ..errors import CodedHTTPException
from ..ratelimit import consume_file_quota
from ..security.llm_config import InvalidLLMConfigError, LLMConfig, parse_llm_config
from ..utils import (
    REQUEST_TIMEOUT,
    ConversionResult,
    error_fields,
    failed_result,
    sanitize_filename,
    validate_url,
)
from ..worker import (
    ConversionTimeoutError,
    WorkerCrashedError,
    convert_file_task,
    convert_url_task,
    run_in_worker,
)

log = logging.getLogger("markitdown")

router = APIRouter()

# Bounds how many conversions are queued into the workers at once.
CONVERT_SEMAPHORE = asyncio.Semaphore(max(1, config.CONVERT_WORKERS) * 2)


def _llm_config(api_key: str | None, base_url: str | None, model: str | None) -> LLMConfig | None:
    """Validated per-request LLM config, or None to use the shared converter."""
    if not api_key:
        return None
    try:
        cfg = parse_llm_config(api_key, base_url, model)
    except InvalidLLMConfigError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    if not ocr_available():
        raise HTTPException(
            status_code=501,
            detail="OCR is not available on this server (optional dependencies not installed).",
        )
    return cfg


class FileTooLargeError(Exception):
    pass


async def read_limited(upload: UploadFile, limit: int) -> bytes:
    """Read an upload in chunks, aborting as soon as it exceeds `limit` bytes."""
    buf = bytearray()
    while chunk := await upload.read(1024 * 1024):
        buf += chunk
        if len(buf) > limit:
            raise FileTooLargeError
    return bytes(buf)


# ---------------------------------------------------------------------------
# POST /api/convert/file
# ---------------------------------------------------------------------------
@router.post("/convert/file")
async def convert_file(
    request: Request,
    files: list[UploadFile] = File(...),
    x_llm_api_key: str | None = Header(None),
    x_llm_base_url: str | None = Header(None),
    x_llm_model: str | None = Header(None),
):
    """Upload one or more files and convert each to Markdown."""
    if len(files) > config.MAX_FILES_PER_BATCH:
        raise HTTPException(
            status_code=422,
            detail=f"Maximum {config.MAX_FILES_PER_BATCH} files per batch",
        )
    consume_file_quota(request, len(files))
    llm = _llm_config(x_llm_api_key, x_llm_base_url, x_llm_model)

    results: list[ConversionResult] = []
    for file in files:
        filename = sanitize_filename(file.filename or "unnamed")

        try:
            content = await read_limited(file, config.MAX_FILE_SIZE)
        except FileTooLargeError:
            max_mb = config.MAX_FILE_SIZE // (1024 * 1024)
            results.append(
                failed_result(
                    filename, "FILE_TOO_LARGE", f"File too large (max {max_mb}MB)", max_mb=max_mb
                )
            )
            continue

        try:
            async with CONVERT_SEMAPHORE:
                result = await run_in_worker(
                    convert_file_task, content, filename, llm, timeout=config.CONVERT_TIMEOUT
                )
        except ConversionTimeoutError:
            log.warning("Conversion timed out for '%s'", filename)
            result = failed_result(
                filename,
                "TIMEOUT",
                f"Conversion timed out after {config.CONVERT_TIMEOUT}s",
                seconds=config.CONVERT_TIMEOUT,
            )
        except WorkerCrashedError:
            log.error("Conversion worker crashed on '%s'", filename)
            result = failed_result(
                filename,
                "WORKER_CRASHED",
                "Conversion failed: the file could not be processed safely.",
            )
        results.append(result)

    return results


# ---------------------------------------------------------------------------
# Request model for URL conversion
# ---------------------------------------------------------------------------
class UrlRequest(BaseModel):
    url: str = Field(max_length=2048)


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
        raise CodedHTTPException(
            422, str(e), getattr(e, "code", "VALIDATION_ERROR"), getattr(e, "params", None)
        ) from e

    llm = _llm_config(x_llm_api_key, x_llm_base_url, x_llm_model)

    try:
        async with CONVERT_SEMAPHORE:
            return await run_in_worker(convert_url_task, url, llm, timeout=REQUEST_TIMEOUT)
    except ConversionTimeoutError:
        return {
            "url": url,
            "markdown": None,
            "title": None,
            **error_fields(
                "TIMEOUT", f"Request timed out after {REQUEST_TIMEOUT}s", seconds=REQUEST_TIMEOUT
            ),
        }
    except WorkerCrashedError:
        log.error("Conversion worker crashed on URL %s", url)
        return {
            "url": url,
            "markdown": None,
            "title": None,
            **error_fields(
                "WORKER_CRASHED", "Conversion failed: the document could not be processed safely."
            ),
        }


# ---------------------------------------------------------------------------
# Request/Response models for ZIP download
# ---------------------------------------------------------------------------
class DownloadZipItem(BaseModel):
    filename: str = Field(max_length=300)
    markdown: str


class DownloadZipRequest(BaseModel):
    files: list[DownloadZipItem] = Field(max_length=config.MAX_ZIP_ITEMS)


def _unique_name(name: str, used: set[str]) -> str:
    """a.md, a (2).md, a (3).md ... so no ZIP entry silently overwrites another."""
    stem, dot, ext = name.rpartition(".")
    if not dot:
        stem, ext = name, ""
    candidate, n = name, 1
    while candidate.lower() in used:
        n += 1
        candidate = f"{stem} ({n}).{ext}" if ext else f"{stem} ({n})"
    used.add(candidate.lower())
    return candidate


# ---------------------------------------------------------------------------
# POST /api/convert/download-zip
# ---------------------------------------------------------------------------
@router.post("/convert/download-zip")
async def convert_download_zip(request: DownloadZipRequest):
    """Download multiple converted files as a single ZIP archive."""
    if not request.files:
        raise HTTPException(status_code=400, detail="No files to download")
    if sum(len(i.markdown) for i in request.files) > config.MAX_ZIP_TOTAL_CHARS:
        raise HTTPException(status_code=413, detail="Content too large to archive")

    buf = io.BytesIO()
    used: set[str] = set()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for item in request.files:
            safe_name = sanitize_filename(item.filename)
            md_name = safe_name.rsplit(".", 1)[0] + ".md" if "." in safe_name else safe_name + ".md"
            zf.writestr(_unique_name(md_name, used), item.markdown)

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
            "max_file_size": config.MAX_FILE_SIZE,
            "max_files_per_batch": config.MAX_FILES_PER_BATCH,
            "max_request_bytes": config.MAX_REQUEST_BYTES,
        },
        "ocr": {
            "server_enabled": get_ocr_status()["enabled"],
            "user_key_supported": ocr_available(),
        },
    }
