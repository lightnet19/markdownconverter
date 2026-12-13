import io
import logging
import os
import re
import unicodedata
from typing import Any, NotRequired, TypedDict

from markitdown import (
    FileConversionException,
    MarkItDown,
    ResourceLimitExceeded,
    StreamInfo,
    UnsupportedFormatException,
)

from . import config
from .security.url_guard import validate_public_url

log = logging.getLogger("markitdown")


class ConversionResult(TypedDict):
    filename: str
    markdown: str | None
    title: str | None
    error: str | None
    # Present only on failures: a stable code the UI translates, plus values for its placeholders.
    error_code: NotRequired[str]
    error_params: NotRequired[dict[str, object]]


def failed_result(filename: str, code: str, message: str, **params: object) -> ConversionResult:
    """A failed file result: English message plus a code (and values) the UI translates."""
    result: ConversionResult = {
        "filename": filename,
        "markdown": None,
        "title": None,
        "error": message,
        "error_code": code,
    }
    if params:
        result["error_params"] = params
    return result


def error_fields(code: str, message: str, **params: object) -> dict[str, Any]:
    """The `error*` keys for URL results (which have `url` instead of `filename`)."""
    fields: dict[str, Any] = {"error": message, "error_code": code}
    if params:
        fields["error_params"] = params
    return fields


# ---------------------------------------------------------------------------
# Configuration (from environment variables)
# ---------------------------------------------------------------------------
MAX_FILE_SIZE = config.MAX_FILE_SIZE
MAX_FILES_PER_BATCH = config.MAX_FILES_PER_BATCH
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "30"))  # seconds


# ---------------------------------------------------------------------------
# URL validation (SSRF prevention) — see backend/security/url_guard.py
# ---------------------------------------------------------------------------
def validate_url(url: str) -> str:
    """Validate a user-supplied URL. Returns the cleaned URL or raises ValueError."""
    return validate_public_url(url)


# ---------------------------------------------------------------------------
# Filename sanitisation
# ---------------------------------------------------------------------------
def sanitize_filename(filename: str, max_len: int = 200) -> str:
    """Strip path components, control/format characters and dot-only names."""
    # Normalise Windows separators first so basename works on Linux too.
    name = unicodedata.normalize("NFKC", filename).replace("\\", "/")
    name = os.path.basename(name)
    # Drop control (Cc) and format (Cf, e.g. RTL override) characters.
    name = "".join(ch for ch in name if unicodedata.category(ch) not in ("Cc", "Cf"))
    name = re.sub(r'[<>:"/\\|?*]', "", name).strip().strip(".")
    return name[:max_len] or "unnamed_file"


# ---------------------------------------------------------------------------
# PDF fallback helpers: pdfminer-lenient → pdfplumber → pypdfium2
# ---------------------------------------------------------------------------
def _is_pdf_bytes(file_bytes: bytes) -> bool:
    """Check if the file starts with the PDF magic bytes '%PDF-'."""
    return file_bytes[:5] == b"%PDF-"


def _pdf_fallback_pdfminer_lenient(file_bytes: bytes, filename: str) -> str | None:
    """
    Try pdfminer with the lenient CachingPDFParser which tolerates
    malformed headers (e.g. PDFs without a proper /Root object at the
    expected offset).
    Returns a Markdown string, or None if extraction fails.
    """
    try:
        from pdfminer.high_level import extract_text_to_fp
        from pdfminer.layout import LAParams

        buf = io.BytesIO()
        extract_text_to_fp(
            io.BytesIO(file_bytes),
            buf,
            laparams=LAParams(),
            output_type="text",
            codec="utf-8",
            caching=True,
        )
        text = buf.getvalue().decode("utf-8", errors="replace").strip()
        if text:
            log.info("PDF fallback (pdfminer-lenient) succeeded for '%s'", filename)
            return text
        return None
    except Exception as e:
        log.warning("PDF fallback pdfminer-lenient failed for '%s': %s", filename, e)
        return None


def _pdf_fallback_pdfplumber(file_bytes: bytes, filename: str) -> str | None:
    """
    Try to extract text from a PDF using pdfplumber.
    Returns a Markdown string, or None if extraction fails.
    """
    try:
        import pdfplumber

        lines: list[str] = []
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            title = None
            if pdf.metadata:
                title = pdf.metadata.get("Title") or None
            if title:
                lines.append(f"# {title}\n")

            for page_num, page in enumerate(pdf.pages[: config.MAX_PDF_PAGES], 1):
                text = page.extract_text()
                if text and text.strip():
                    lines.append(f"\n<!-- Page {page_num} -->\n")
                    lines.append(text.strip())

                tables = page.extract_tables()
                for table in tables:
                    if not table:
                        continue
                    md_table: list[str] = []
                    for i, row in enumerate(table):
                        cells = [str(c or "").replace("\n", " ").strip() for c in row]
                        md_table.append("| " + " | ".join(cells) + " |")
                        if i == 0:
                            md_table.append("|" + "|".join(["---"] * len(cells)) + "|")
                    lines.append("\n" + "\n".join(md_table))

        result = "\n".join(lines).strip()
        if result:
            log.info("PDF fallback (pdfplumber) succeeded for '%s'", filename)
            return result
        return None
    except Exception as e:
        log.warning("PDF fallback pdfplumber failed for '%s': %s", filename, e)
        return None


def _pdf_fallback_pypdfium2(file_bytes: bytes, filename: str) -> str | None:
    """
    Try to extract text from a PDF using pypdfium2 as last resort.
    Returns a Markdown string, or None if extraction fails.
    """
    try:
        import pypdfium2 as pdfium

        lines: list[str] = []
        doc = pdfium.PdfDocument(io.BytesIO(file_bytes))
        try:
            for page_num in range(min(len(doc), config.MAX_PDF_PAGES)):
                page = doc[page_num]
                text_page = page.get_textpage()
                try:
                    text = text_page.get_text_range()
                finally:
                    text_page.close()
                    page.close()
                if text and text.strip():
                    lines.append(f"\n<!-- Page {page_num + 1} -->\n")
                    lines.append(text.strip())
        finally:
            doc.close()

        result = "\n".join(lines).strip()
        if result:
            log.info("PDF fallback (pypdfium2) succeeded for '%s'", filename)
            return result
        return None
    except Exception as e:
        log.warning("PDF fallback pypdfium2 failed for '%s': %s", filename, e)
        return None


def _pdf_requires_password(file_bytes: bytes) -> bool:
    """True if the PDF is encrypted and cannot be opened with an empty password.

    PDFs protected only by an *owner* password (print/copy restrictions) open with an empty user
    password and are converted normally, so they are NOT reported as password-protected.
    """
    try:
        from pdfminer.pdfdocument import PDFDocument, PDFPasswordIncorrect
        from pdfminer.pdfparser import PDFParser

        try:
            PDFDocument(PDFParser(io.BytesIO(file_bytes)), password="")
        except PDFPasswordIncorrect:
            return True
    except Exception as e:  # noqa: BLE001 - detection is best effort; fall through to generic error
        log.debug("PDF password probe inconclusive: %s", e)
    return False


PDF_PASSWORD_ERROR = (
    "This PDF is password-protected. Remove the password (open it in a PDF viewer and save an "
    "unprotected copy) and try again."
)


def _convert_pdf_with_fallbacks(file_bytes: bytes, filename: str) -> str | None:
    """
    Attempt PDF extraction in order:
      1. pdfminer (lenient/high-level)
      2. pdfplumber
      3. pypdfium2
    Returns the first successful Markdown text, or None.
    """
    for fallback_fn in (
        _pdf_fallback_pdfminer_lenient,
        _pdf_fallback_pdfplumber,
        _pdf_fallback_pypdfium2,
    ):
        result = fallback_fn(file_bytes, filename)
        if result:
            return result
    return None


# ---------------------------------------------------------------------------
# Safe conversion wrapper
# ---------------------------------------------------------------------------
# Extensions handled by markitdown's AudioConverter (speech-to-text via a third-party service).
AUDIO_EXTENSIONS = frozenset({".wav", ".mp3", ".m4a", ".mp4"})


def safe_convert(
    md: MarkItDown,
    file_bytes: bytes,
    filename: str,
    extension: str | None = None,
) -> ConversionResult:
    """
    Safely convert a file payload to Markdown.
    Returns a dict with keys: filename, markdown, title, error.

    For PDF files, if the primary converter (pdfminer) fails with a syntax error,
    it automatically falls back to pdfplumber and then pypdfium2.
    """
    safe_name = sanitize_filename(filename)
    ext = extension or os.path.splitext(filename)[1].lower()

    # Also detect PDF by magic bytes in case the extension is missing/wrong
    is_pdf = ext in (".pdf",) or _is_pdf_bytes(file_bytes)
    if is_pdf and ext != ".pdf":
        ext = ".pdf"
        log.info("Detected PDF by magic bytes for '%s'", safe_name)

    if ext in AUDIO_EXTENSIONS and not config.ENABLE_AUDIO:
        return failed_result(
            safe_name,
            "AUDIO_DISABLED",
            "Audio transcription is disabled on this server (it would send the audio to a "
            "third-party service).",
        )

    try:
        stream = io.BytesIO(file_bytes)
        stream_info = StreamInfo(
            extension=ext,
            filename=safe_name,
            mimetype="application/pdf" if is_pdf else None,
        )
        result = md.convert_stream(stream, stream_info=stream_info)
        return {
            "filename": safe_name,
            "markdown": result.markdown,
            "title": result.title,
            "error": None,
        }

    except UnsupportedFormatException:
        return failed_result(
            safe_name,
            "UNSUPPORTED_FORMAT",
            f"Unsupported format: '{ext or 'unknown'}'",
            ext=ext or "?",
        )

    except ResourceLimitExceeded as e:
        # Deliberate safety limit (huge/zip-bomb-like input): never retry with other parsers.
        log.warning("Resource limit hit for '%s': %s", safe_name, e)
        return failed_result(
            safe_name, "RESOURCE_LIMIT", "File is too large or complex to convert safely."
        )

    except MemoryError:
        raise

    except (FileConversionException, Exception) as primary_error:
        primary_msg = str(primary_error)
        log.warning("Primary converter failed for '%s': %s", safe_name, primary_msg)

        # ---- PDF-specific fallback path ----
        if is_pdf:
            if _pdf_requires_password(file_bytes):
                log.info("PDF '%s' requires a password", safe_name)
                return failed_result(safe_name, "PDF_PASSWORD", PDF_PASSWORD_ERROR)
            log.info("Attempting PDF fallback converters for '%s'", safe_name)
            fallback_md = _convert_pdf_with_fallbacks(file_bytes, safe_name)

            if fallback_md:
                return {
                    "filename": safe_name,
                    "markdown": fallback_md,
                    "title": None,
                    "error": None,
                }
            else:
                # All fallbacks exhausted — return a helpful error message
                return failed_result(
                    safe_name,
                    "PDF_FAILED",
                    "PDF conversion failed. The file may be corrupted "
                    "or image-only (scanned PDF without a text layer). "
                    "See server logs for details.",
                )

        # Non-PDF error — return original error message
        return failed_result(
            safe_name,
            "CONVERSION_FAILED",
            "Conversion failed. The file may be corrupted or malformed.",
        )
