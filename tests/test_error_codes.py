"""Per-file/URL errors carry a stable code that the UI translates."""

import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import config, utils
from backend.app import app
from backend.deps import init_markitdown
from backend.error_codes import FILE_ERROR_CODES
from backend.security.url_guard import ResponseTooLargeError, UnsafeURLError, validate_public_url

ROOT = Path(__file__).parent.parent
FILES = Path(__file__).parent / "test_files"


@pytest.fixture(scope="module")
def md():
    return init_markitdown()


@pytest.fixture
def client():
    init_markitdown()
    return TestClient(app)


def test_i18n_has_exactly_the_registered_codes():
    src = (ROOT / "frontend" / "js" / "i18n.js").read_text(encoding="utf-8")
    in_ui = set(re.findall(r"'ferr\.([A-Z_]+)':", src))
    assert in_ui == set(FILE_ERROR_CODES)


def test_every_code_used_in_the_backend_is_registered():
    sources = [
        *(ROOT / "backend").glob("*.py"),
        *(ROOT / "backend" / "routers").glob("*.py"),
        *(ROOT / "backend" / "security").glob("*.py"),
    ]
    used: set[str] = set()
    for path in sources:
        text = path.read_text(encoding="utf-8")
        used |= set(re.findall(r"failed_result\(\s*[\w.]+,\s*\"([A-Z_]+)\"", text))
        used |= set(re.findall(r"error_fields\(\s*\"([A-Z_]+)\"", text))
        used |= set(re.findall(r"UnsafeURLError\([^)]*?,\s*\"([A-Z_]+)\"", text))
        used |= set(re.findall(r"code = \"(URL_[A-Z_]+)\"", text))
    assert used, "found no error codes; the regexes are stale"
    assert used <= set(FILE_ERROR_CODES), used - set(FILE_ERROR_CODES)


def test_unsupported_format_has_code_and_params():
    from markitdown import UnsupportedFormatException

    class Unsupported:
        def convert_stream(self, *args, **kwargs):
            raise UnsupportedFormatException("nope")

    result = utils.safe_convert(Unsupported(), b"\x00\x01\x02", "x.xyz")  # type: ignore[arg-type]
    assert result["error_code"] == "UNSUPPORTED_FORMAT"
    assert result["error_params"] == {"ext": ".xyz"}
    assert "Unsupported format" in (result["error"] or "")


def test_password_protected_pdf_has_code(md):
    data = (FILES / "encrypted_aes256.pdf").read_bytes()
    assert utils.safe_convert(md, data, "a.pdf")["error_code"] == "PDF_PASSWORD"


def test_truncated_pdf_has_pdf_failed_code(md):
    data = (FILES / "minimal.pdf").read_bytes()[:300]
    assert utils.safe_convert(md, data, "a.pdf")["error_code"] == "PDF_FAILED"


def test_audio_disabled_has_code(md, monkeypatch):
    monkeypatch.setattr(config, "ENABLE_AUDIO", False)
    assert utils.safe_convert(md, b"RIFF", "a.wav")["error_code"] == "AUDIO_DISABLED"


def test_successful_result_has_no_error_keys(md):
    result = utils.safe_convert(md, b"hello", "a.txt")
    assert result["error"] is None
    assert "error_code" not in result and "error_params" not in result


def test_api_file_too_large_reports_code_and_limit(client, monkeypatch):
    monkeypatch.setattr(config, "MAX_FILE_SIZE", 2 * 1024 * 1024)
    resp = client.post(
        "/api/convert/file", files=[("files", ("big.txt", b"x" * (3 * 1024 * 1024), "text/plain"))]
    )
    item = resp.json()[0]
    assert item["error_code"] == "FILE_TOO_LARGE"
    assert item["error_params"] == {"max_mb": 2}
    assert "too large" in item["error"]


@pytest.mark.parametrize(
    ("url", "code"),
    [
        ("http://127.0.0.1/", "URL_NON_PUBLIC"),
        ("ftp://example.com/", "URL_SCHEME"),
        ("https://user:pw@example.com/", "URL_CREDENTIALS"),
        ("https://example.com:22/", "URL_PORT"),
        ("not a url", "URL_INVALID"),
        ("https:///path", "URL_INVALID"),
    ],
)
def test_url_validation_errors_carry_codes(fake_dns, url, code):
    with pytest.raises(UnsafeURLError) as info:
        validate_public_url(url)
    assert info.value.code == code


def test_unresolvable_host_has_code(monkeypatch):
    import socket

    def boom(*args, **kwargs):
        raise socket.gaierror("no such host")

    monkeypatch.setattr(socket, "getaddrinfo", boom)
    with pytest.raises(UnsafeURLError) as info:
        validate_public_url("https://does-not-exist.example/")
    assert info.value.code == "URL_UNRESOLVED"


def test_response_too_large_has_code_and_params():
    err = ResponseTooLargeError(10 * 1024 * 1024)
    assert err.code == "URL_TOO_LARGE"
    assert err.params == {"max_mb": 10}
    assert "10MB" in str(err)


def test_api_url_validation_error_body_has_code(client):
    resp = client.post("/api/convert/url", json={"url": "http://127.0.0.1/"})
    assert resp.status_code == 422
    body = resp.json()["error"]
    assert body["code"] == "URL_NON_PUBLIC"
    assert "non-public" in body["message"]


def test_api_url_port_error_keeps_validation_status(client):
    resp = client.post("/api/convert/url", json={"url": "https://example.com:22/"})
    assert resp.status_code == 422
