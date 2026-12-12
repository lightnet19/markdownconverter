"""Phase 2: workers, limits, rate limiting, ZIP, PDF fallback, OCR gating."""

import asyncio
import io
import os
import sys
import time
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend import config, worker
from backend.app import app

FILES = Path(__file__).parent / "test_files"


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


@pytest.fixture
def process_mode(monkeypatch):
    monkeypatch.setattr(config, "CONVERT_MODE", "process")
    monkeypatch.setattr(config, "CONVERT_WORKERS", 1)
    yield
    worker.shutdown_pool()


# ---- F2-01: process workers ----


def test_process_worker_converts_file(process_mode):
    result = asyncio.run(
        worker.run_in_worker(
            worker.convert_file_task, b"<h1>Hi there</h1>", "a.html", None, timeout=60
        )
    )
    assert result["error"] is None
    assert "Hi there" in result["markdown"]


def test_process_worker_timeout_kills_task_and_recovers(process_mode):
    async def run():
        t0 = time.monotonic()
        with pytest.raises(worker.ConversionTimeoutError):
            await worker.run_in_worker(time.sleep, 120, timeout=3)
        elapsed = time.monotonic() - t0
        # The pool must still work after the stuck worker was killed.
        ok = await worker.run_in_worker(
            worker.convert_file_task, b"<p>after</p>", "b.html", None, timeout=60
        )
        return elapsed, ok

    elapsed, ok = asyncio.run(run())
    assert elapsed < 30
    assert "after" in ok["markdown"]


def test_process_worker_crash_is_reported(process_mode):
    with pytest.raises(worker.WorkerCrashedError):
        asyncio.run(worker.run_in_worker(os._exit, 1, timeout=30))


def test_endpoint_reports_timeout(client, monkeypatch):
    async def boom(*a, **k):
        raise worker.ConversionTimeoutError

    from backend.routers import convert

    monkeypatch.setattr(convert, "run_in_worker", boom)
    resp = client.post("/api/convert/file", files={"files": ("a.html", b"<h1>x</h1>", "text/html")})
    assert resp.status_code == 200
    assert "timed out" in resp.json()[0]["error"]


# ---- F2-02: limits ----


def test_request_too_large_by_content_length(client, monkeypatch):
    monkeypatch.setattr(config, "MAX_REQUEST_BYTES", 1000)
    resp = client.post("/api/convert/file", files={"files": ("a.txt", b"x" * 5000, "text/plain")})
    assert resp.status_code == 413
    assert resp.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"


def test_request_too_large_when_chunked(client, monkeypatch):
    monkeypatch.setattr(config, "MAX_REQUEST_BYTES", 1000)

    def gen():
        for _ in range(10):
            yield b"x" * 500

    resp = client.post(
        "/api/convert/url", content=gen(), headers={"Content-Type": "application/json"}
    )
    assert resp.status_code == 413


def test_single_file_over_limit_reported_per_file(client, monkeypatch):
    monkeypatch.setattr(config, "MAX_FILE_SIZE", 100)
    resp = client.post(
        "/api/convert/file",
        files=[
            ("files", ("big.txt", b"x" * 500, "text/plain")),
            ("files", ("ok.txt", b"hello", "text/plain")),
        ],
    )
    data = resp.json()
    assert "too large" in data[0]["error"]
    assert data[1]["error"] is None


def test_zip_rejects_empty_and_too_many(client):
    assert client.post("/api/convert/download-zip", json={"files": []}).status_code == 400
    items = [{"filename": f"{i}.txt", "markdown": "x"} for i in range(config.MAX_ZIP_ITEMS + 1)]
    assert client.post("/api/convert/download-zip", json={"files": items}).status_code == 422


def test_zip_total_chars_limit(client, monkeypatch):
    monkeypatch.setattr(config, "MAX_ZIP_TOTAL_CHARS", 10)
    resp = client.post(
        "/api/convert/download-zip", json={"files": [{"filename": "a.txt", "markdown": "x" * 11}]}
    )
    assert resp.status_code == 413


# ---- F2-06: ZIP name de-duplication ----


def test_zip_duplicate_names_are_unique(client):
    resp = client.post(
        "/api/convert/download-zip",
        json={
            "files": [
                {"filename": "a.txt", "markdown": "1"},
                {"filename": "a.pdf", "markdown": "2"},
                {"filename": "A.docx", "markdown": "3"},
            ]
        },
    )
    names = zipfile.ZipFile(io.BytesIO(resp.content)).namelist()
    assert len(names) == len(set(n.lower() for n in names)) == 3


# ---- F2-04: rate limiting ----


def test_forwarded_for_ignored_without_trusted_proxy(client, monkeypatch):
    monkeypatch.setattr(config, "TRUSTED_PROXY_HOPS", 0)
    from backend import ratelimit

    monkeypatch.setitem(ratelimit.ENDPOINT_LIMITS, "/api/convert/download-zip", 2)
    body = {"files": [{"filename": "a.txt", "markdown": "x"}]}
    codes = [
        client.post(
            "/api/convert/download-zip", json=body, headers={"X-Forwarded-For": f"9.9.9.{i}"}
        ).status_code
        for i in range(3)
    ]
    assert codes == [200, 200, 429]  # spoofed header gave no fresh quota


def test_trusted_proxy_separates_clients(client, monkeypatch):
    monkeypatch.setattr(config, "TRUSTED_PROXY_HOPS", 1)
    from backend import ratelimit

    monkeypatch.setitem(ratelimit.ENDPOINT_LIMITS, "/api/convert/download-zip", 1)
    body = {"files": [{"filename": "a.txt", "markdown": "x"}]}

    def post(xff):
        return client.post(
            "/api/convert/download-zip", json=body, headers={"X-Forwarded-For": xff}
        ).status_code

    assert post("1.1.1.1") == 200
    assert post("1.1.1.1") == 429
    assert post("2.2.2.2") == 200  # different real client
    # Attacker prepends fake entries; the right-most (proxy-appended) entry still counts.
    assert post("5.5.5.5, 1.1.1.1") == 429


def test_file_quota_counts_each_file(client, monkeypatch):
    monkeypatch.setattr(config, "RATE_LIMIT_FILES", 3)
    files = [("files", (f"{i}.txt", b"x", "text/plain")) for i in range(2)]
    assert client.post("/api/convert/file", files=files).status_code == 200
    assert client.post("/api/convert/file", files=files).status_code == 429


def test_rate_limit_state_is_purged(monkeypatch):
    from backend import ratelimit

    ratelimit.request_log.clear()
    for i in range(50):
        ratelimit.request_log[(f"10.0.0.{i}", "/x")] = [time.time() - 10_000]
    ratelimit._purge(time.time())
    assert len(ratelimit.request_log) == 0


# ---- F2-03 / TEST-02: real documents and PDF handling ----


@pytest.mark.parametrize(
    "name", ["sample.pdf", "sample.docx", "sample.pptx", "sample.xlsx", "sample.xls", "sample.html"]
)
def test_sample_documents_convert(client, name):
    data = (FILES / name).read_bytes()
    resp = client.post("/api/convert/file", files={"files": (name, data)})
    result = resp.json()[0]
    assert result["error"] is None, result["error"]
    assert result["markdown"].strip()


def test_corrupt_pdf_returns_clean_error(client):
    data = (FILES / "sample.pdf").read_bytes()[:3000]
    resp = client.post("/api/convert/file", files={"files": ("broken.pdf", data)})
    assert resp.status_code == 200
    result = resp.json()[0]
    assert result["markdown"] is None or result["markdown"].strip()
    if result["error"]:
        assert "Traceback" not in result["error"]
        assert "pdfminer" not in result["error"].lower()


def test_resource_limit_skips_fallbacks(monkeypatch):
    from markitdown import ResourceLimitExceeded

    from backend import utils

    class Boom:
        def convert_stream(self, *a, **k):
            raise ResourceLimitExceeded("too big")

    called = []
    monkeypatch.setattr(utils, "_convert_pdf_with_fallbacks", lambda *a: called.append(1))
    result = utils.safe_convert(Boom(), b"%PDF-1.4 x", "a.pdf")  # type: ignore[arg-type]
    assert not called
    assert "too large or complex" in result["error"]


# ---- F2-05: OCR gating ----


def test_user_key_without_ocr_support_is_501(client, monkeypatch):
    from backend.routers import convert

    monkeypatch.setattr(convert, "ocr_available", lambda: False)
    resp = client.post(
        "/api/convert/file",
        files={"files": ("a.html", b"<h1>x</h1>", "text/html")},
        headers={"X-LLM-API-Key": "sk-test12345"},
    )
    assert resp.status_code == 501
    assert resp.json()["error"]["code"] == "NOT_IMPLEMENTED"


def test_info_reports_ocr_support(client):
    info = client.get("/api/info").json()
    assert isinstance(info["ocr"]["user_key_supported"], bool)
    assert info["limits"]["max_request_bytes"] > 0


def test_custom_markitdown_cache_reuses_instance(monkeypatch):
    from backend import deps
    from backend.security.llm_config import LLMConfig

    deps._custom_cache.clear()
    cfg = LLMConfig(api_key="sk-test12345", base_url="", model="gpt-4o")
    a = deps.get_custom_markitdown(cfg)
    b = deps.get_custom_markitdown(cfg)
    c = deps.get_custom_markitdown(LLMConfig(api_key="sk-other12345", base_url="", model="gpt-4o"))
    assert a is b
    assert a is not c
