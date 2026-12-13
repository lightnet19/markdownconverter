"""Password-protected PDFs get a specific error; owner-only and plain PDFs still convert."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import utils
from backend.app import app
from backend.deps import init_markitdown

FILES = Path(__file__).parent / "test_files"


def _read(name: str) -> bytes:
    return (FILES / name).read_bytes()


@pytest.fixture(scope="module")
def md():
    return init_markitdown()


@pytest.mark.parametrize("name", ["encrypted_aes256.pdf", "encrypted_rc4.pdf"])
def test_password_protected_pdf_gets_specific_error(md, name):
    result = utils.safe_convert(md, _read(name), name)
    assert result["markdown"] is None
    assert result["error"] == utils.PDF_PASSWORD_ERROR
    assert "password" in result["error"].lower()


def test_owner_password_only_pdf_still_converts(md):
    result = utils.safe_convert(md, _read("owner_only.pdf"), "owner_only.pdf")
    assert result["error"] is None
    assert "Hello secret PDF" in (result["markdown"] or "")


def test_plain_pdf_converts(md):
    result = utils.safe_convert(md, _read("minimal.pdf"), "minimal.pdf")
    assert result["error"] is None
    assert "Hello plain PDF" in (result["markdown"] or "")


def test_corrupt_pdf_keeps_generic_error_without_encryption_claim(md):
    result = utils.safe_convert(md, _read("minimal.pdf")[:300], "bad.pdf")  # truncated
    assert result["markdown"] is None
    assert result["error"] and "PDF conversion failed" in result["error"]
    assert "encrypted" not in result["error"].lower()
    assert result["error"] != utils.PDF_PASSWORD_ERROR


def test_password_probe_is_false_for_garbage_and_plain():
    assert utils._pdf_requires_password(b"garbage") is False
    assert utils._pdf_requires_password(_read("minimal.pdf")) is False
    assert utils._pdf_requires_password(_read("owner_only.pdf")) is False
    assert utils._pdf_requires_password(_read("encrypted_aes256.pdf")) is True


def test_api_reports_password_protected_pdf():
    init_markitdown()
    client = TestClient(app)
    resp = client.post(
        "/api/convert/file",
        files={"files": ("locked.pdf", _read("encrypted_aes256.pdf"), "application/pdf")},
    )
    assert resp.status_code == 200
    item = resp.json()[0]
    assert item["markdown"] is None
    assert item["error"] == utils.PDF_PASSWORD_ERROR
