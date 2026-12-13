"""Unit tests for PDF fallbacks and converter initialisation."""

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend import deps, utils

PDF = (Path(__file__).parent / "test_files" / "sample.pdf").read_bytes()


@pytest.mark.parametrize(
    "fn",
    [
        utils._pdf_fallback_pdfminer_lenient,
        utils._pdf_fallback_pdfplumber,
        utils._pdf_fallback_pypdfium2,
    ],
)
def test_each_pdf_fallback_extracts_text(fn):
    text = fn(PDF, "sample.pdf")
    assert text and text.strip()


@pytest.mark.parametrize(
    "fn",
    [
        utils._pdf_fallback_pdfminer_lenient,
        utils._pdf_fallback_pdfplumber,
        utils._pdf_fallback_pypdfium2,
    ],
)
def test_pdf_fallbacks_return_none_on_garbage(fn):
    assert fn(b"%PDF-1.4 not really a pdf", "x.pdf") is None


def test_pdf_fallback_chain_and_page_cap(monkeypatch):
    from backend import config

    monkeypatch.setattr(config, "MAX_PDF_PAGES", 1)
    text = utils._pdf_fallback_pypdfium2(PDF, "sample.pdf")
    assert text is not None
    assert text.count("<!-- Page") <= 1
    assert utils._convert_pdf_with_fallbacks(PDF, "sample.pdf")
    assert utils._convert_pdf_with_fallbacks(b"junk", "x.pdf") is None


def test_pdf_detected_by_magic_bytes_when_extension_wrong():
    md = deps.get_markitdown()
    result = utils.safe_convert(md, PDF, "renamed.bin")
    assert result["error"] is None
    assert result["markdown"]


def test_pdf_primary_failure_uses_fallback(monkeypatch):
    class Failing:
        def convert_stream(self, *a, **k):
            raise RuntimeError("parser exploded")

    result = utils.safe_convert(Failing(), PDF, "a.pdf")  # type: ignore[arg-type]
    assert result["error"] is None  # recovered by a fallback
    assert result["markdown"]


def test_non_pdf_failure_message_is_generic():
    class Failing:
        def convert_stream(self, *a, **k):
            raise RuntimeError("secret internal detail")

    result = utils.safe_convert(Failing(), b"x", "a.docx")  # type: ignore[arg-type]
    assert "secret" not in result["error"]


def test_init_without_llm_key_keeps_ocr_disabled(monkeypatch):
    monkeypatch.setattr(deps, "_md", None)
    monkeypatch.setattr(deps, "_ocr_enabled", False)
    monkeypatch.setenv("OCR_ENABLED", "true")
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    deps.init_markitdown()
    assert deps.get_ocr_status()["enabled"] is False


def test_init_with_key_but_missing_dependency_degrades(monkeypatch):
    monkeypatch.setattr(deps, "_md", None)
    monkeypatch.setattr(deps, "_ocr_enabled", False)
    monkeypatch.setenv("OCR_ENABLED", "true")
    monkeypatch.setenv("LLM_API_KEY", "sk-test12345")
    monkeypatch.setitem(sys.modules, "openai", None)  # makes `import openai` raise ImportError
    md = deps.init_markitdown()
    assert md is not None
    assert deps.get_ocr_status()["enabled"] is False
