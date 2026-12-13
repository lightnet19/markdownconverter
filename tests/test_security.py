"""Regression tests for Phase 0 security fixes (path traversal, SSRF, LLM headers)."""

import os
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend.app import app
from backend.deps import init_markitdown
from backend.security.llm_config import InvalidLLMConfigError, parse_llm_config
from backend.security.url_guard import UnsafeURLError, validate_public_url


@pytest.fixture(scope="module")
def client():
    init_markitdown()
    return TestClient(app)


# ---- SEC-01: path traversal / API 404 ----

TRAVERSAL_PATHS = [
    "/%2e%2e/%2e%2e/%2e%2e/%2e%2e/etc/passwd",
    "/..%2f..%2f..%2f..%2fetc%2fpasswd",
    "/%2e%2e/backend/app.py",
    "/static/../backend/app.py",
    "/..%2fbackend%2fapp.py",
    "/%2e%2e%2fbackend%2fapp.py",
]


@pytest.mark.parametrize("path", TRAVERSAL_PATHS)
def test_path_traversal_blocked(client, path):
    resp = client.get(path)
    assert "root:x:0:0" not in resp.text
    assert "import logging" not in resp.text
    assert resp.status_code in (400, 404)


def test_unknown_api_route_is_json_404(client):
    resp = client.get("/api/nonexistent")
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"


def test_seo_files_mime(client):
    assert client.get("/robots.txt").headers["content-type"].startswith("text/plain")
    assert "xml" in client.get("/sitemap.xml").headers["content-type"]
    assert client.get("/llms.txt").status_code == 200
    assert client.get("/ai.txt").status_code == 200


# ---- SEC-02: SSRF ----

BLOCKED_URLS = [
    "http://user@127.0.0.1/",
    "http://[::1]/",
    "http://169.254.169.254/latest/meta-data/",
    "http://2130706433/",
    "http://0x7f000001/",
    "http://127.1/",
    "http://0/",
    "http://LOCALHOST/",
    "http://localhost./",
    "http://[::ffff:127.0.0.1]/",
    "http://100.64.0.1/",
    "http://[fd00::1]/",
    "http://10.0.0.1/",
    "http://192.168.1.1/",
    "http://172.16.0.1/",
    "http://127.0.0.1:22/",
    "ftp://example.com/",
    "file:///etc/passwd",
    "http://",
    "",
]


@pytest.mark.parametrize("url", BLOCKED_URLS)
def test_validate_public_url_blocks(url, fake_dns):
    with pytest.raises(UnsafeURLError):
        validate_public_url(url)


def test_validate_public_url_allows_public(fake_dns):
    assert validate_public_url("https://example.com/page?q=1") == "https://example.com/page?q=1"


def test_hostname_resolving_to_private_ip_blocked(monkeypatch):
    import socket

    def fake(host, port, *a, **k):
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.0.0.5", port))]

    monkeypatch.setattr(socket, "getaddrinfo", fake)
    with pytest.raises(UnsafeURLError):
        validate_public_url("http://rebind.example.net/")


@pytest.mark.parametrize("url", BLOCKED_URLS[:9])
def test_convert_url_endpoint_rejects(client, url, fake_dns):
    resp = client.post("/api/convert/url", json={"url": url})
    assert resp.status_code == 422


def test_safe_session_blocks_redirect_to_internal(fake_dns):
    import requests

    from backend.security.url_guard import SafeSession

    session = SafeSession()
    resp = requests.Response()
    resp.status_code = 302
    resp.url = "https://example.com/"
    resp.headers["Location"] = "http://127.0.0.1/admin"
    with pytest.raises(UnsafeURLError):
        session.get_redirect_target(resp)


# ---- SEC-03: LLM headers ----


def test_llm_config_valid(fake_dns):
    cfg = parse_llm_config("sk-test12345", "https://api.openai.com/v1", "gpt-4o")
    assert cfg.base_url == "https://api.openai.com/v1"
    assert parse_llm_config("sk-test12345", None, None).model == "gpt-4o"


@pytest.mark.parametrize(
    ("key", "base", "model"),
    [
        ("sk-test12345", "http://169.254.169.254/", None),
        ("sk-test12345", "http://api.openai.com/v1", None),
        ("sk-test12345", "https://evil.example.com/v1", None),
        ("sk-test12345", "https://api.openai.com@evil.com/", None),
        ("short", None, None),
        ("sk-test 12345", None, None),
        ("sk-test12345", None, "bad model!"),
        ("sk-test12345", None, "x" * 65),
    ],
)
def test_llm_config_rejects(key, base, model, fake_dns):
    with pytest.raises(InvalidLLMConfigError):
        parse_llm_config(key, base, model)


def test_endpoint_rejects_bad_llm_base_url(client, fake_dns):
    resp = client.post(
        "/api/convert/file",
        files={"files": ("a.html", b"<h1>A</h1>", "text/html")},
        headers={"X-LLM-API-Key": "sk-test12345", "X-LLM-Base-URL": "http://169.254.169.254/"},
    )
    assert resp.status_code == 422


# ---- REL-01: event loop not blocked ----


def test_health_responsive_during_conversion(client):
    import asyncio

    import httpx

    big = ("id,a,b,c\n" + "\n".join(f"{i},abcdef,abcdef,abcdef" for i in range(150000))).encode()

    async def run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as ac:
            task = asyncio.create_task(
                ac.post("/api/convert/file", files={"files": ("big.csv", big, "text/csv")})
            )
            await asyncio.sleep(0.3)
            loop = asyncio.get_running_loop()
            t0 = loop.time()
            resp = await ac.get("/api/health")
            elapsed = loop.time() - t0
            await task
            return resp.status_code, elapsed

    status, elapsed = asyncio.run(run())
    assert status == 200
    assert elapsed < 0.5


# ---- Phase 1 ----


def test_cors_evil_origin_not_allowed(client):
    resp = client.options(
        "/api/convert/file",
        headers={"Origin": "https://evil.com", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in resp.headers
    assert "access-control-allow-credentials" not in resp.headers


def test_cors_allowed_origin(client):
    resp = client.options(
        "/api/convert/file",
        headers={"Origin": "https://markitdown.my.id", "Access-Control-Request-Method": "POST"},
    )
    assert resp.headers["access-control-allow-origin"] == "https://markitdown.my.id"


def test_security_headers_present(client):
    resp = client.get("/")
    h = resp.headers
    assert h["x-content-type-options"] == "nosniff"
    assert "frame-ancestors 'none'" in (
        h.get("content-security-policy") or h["content-security-policy-report-only"]
    )
    assert h["referrer-policy"]
    assert h["x-request-id"]


def test_docs_disabled_by_default(client):
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_health_is_minimal_and_info_has_no_internals(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    info = client.get("/api/info").json()
    assert "converters" not in info
    assert info["limits"]["max_files_per_batch"] >= 1


def test_error_schema_unified(client):
    resp = client.post("/api/convert/url", json={})
    assert resp.status_code == 422
    err = resp.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    assert err["request_id"] and err["request_id"] != "-"
    # A rejected URL reports a specific, translatable code (still HTTP 422).
    resp = client.post("/api/convert/url", json={"url": "http://127.0.0.1/"})
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "URL_NON_PUBLIC"


def test_url_fetch_error_does_not_leak_details(client, monkeypatch, fake_dns):
    import socket

    from backend.security import url_guard

    # Passes validation (public IP) but the connection then fails.
    monkeypatch.setattr(
        url_guard.requests.Session,
        "request",
        lambda *a, **k: (_ for _ in ()).throw(OSError("secret-internal-host:1234 refused")),
    )
    resp = client.post("/api/convert/url", json={"url": "https://example.com/"})
    body = resp.json()
    assert body["error"] == "Could not fetch or convert this URL"
    assert "secret-internal-host" not in resp.text
    assert socket  # keep import used


def test_response_size_limit():
    import requests

    from backend.security.url_guard import ResponseTooLargeError, _limit_response

    r = requests.Response()
    r._content_consumed = True
    r.headers["Content-Length"] = str(50 * 1024 * 1024)
    with pytest.raises(ResponseTooLargeError):
        _limit_response(r, 1024)

    r2 = requests.Response()
    r2._content_consumed = True
    r2.iter_content = lambda chunk_size=1, decode_unicode=False: iter([b"x" * 600, b"x" * 600])  # type: ignore[method-assign]
    wrapped = _limit_response(r2, 1000)
    with pytest.raises(ResponseTooLargeError):
        list(wrapped.iter_content(chunk_size=600))


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("..", "unnamed_file"),
        (".", "unnamed_file"),
        ("", "unnamed_file"),
        ("a\u202egpj.exe", "agpj.exe"),
        ("../../etc/passwd", "passwd"),
        ("C:\\Windows\\system32", "system32"),
        ("report.pdf", "report.pdf"),
    ],
)
def test_sanitize_filename_hardened(raw, expected):
    from backend.utils import sanitize_filename

    assert sanitize_filename(raw) == expected


def test_sanitize_filename_length():
    from backend.utils import sanitize_filename

    assert len(sanitize_filename("a" * 1000 + ".txt")) <= 200
