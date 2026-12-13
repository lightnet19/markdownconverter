"""URL conversion against a local HTTP server (no internet). The SSRF guard is relaxed only for
the test server's port and a fake internal hostname, so redirect/limit behaviour is exercised."""

import os
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from backend import config
from backend.app import app
from backend.security import url_guard
from backend.security.url_guard import UnsafeURLError


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def relaxed_guard(monkeypatch, httpserver):
    """Allow the local server's port; treat the host name `evil.internal` as non-public."""
    monkeypatch.setattr(url_guard, "ALLOWED_PORTS", {httpserver.port})

    def resolve(host, port):
        if host == "evil.internal":
            raise UnsafeURLError("URL points to a non-public address")
        # Connections are pinned to the resolved address, so the "public" answer for the test
        # server must be the loopback address it listens on.
        return ["127.0.0.1"]

    monkeypatch.setattr(url_guard, "resolve_public_ips", resolve)
    return httpserver


def test_url_converts_html(client, relaxed_guard):
    relaxed_guard.expect_request("/page").respond_with_data(
        "<html><body><h1>Local Heading</h1><p>Body text</p></body></html>",
        content_type="text/html",
    )
    resp = client.post("/api/convert/url", json={"url": relaxed_guard.url_for("/page")})
    body = resp.json()
    assert body["error"] is None
    assert "Local Heading" in body["markdown"]


def test_redirect_to_internal_host_is_blocked(client, relaxed_guard):
    relaxed_guard.expect_request("/go").respond_with_data(
        "", status=302, headers={"Location": f"http://evil.internal:{relaxed_guard.port}/secret"}
    )
    resp = client.post("/api/convert/url", json={"url": relaxed_guard.url_for("/go")})
    body = resp.json()
    assert body["markdown"] is None
    assert body["error"]
    assert "evil.internal" not in body["error"]


def test_oversized_remote_document_is_rejected(client, relaxed_guard, monkeypatch):
    monkeypatch.setattr(config, "MAX_URL_RESPONSE_BYTES", 1000)
    relaxed_guard.expect_request("/big").respond_with_data("x" * 5000, content_type="text/plain")
    resp = client.post("/api/convert/url", json={"url": relaxed_guard.url_for("/big")})
    body = resp.json()
    assert body["markdown"] is None
    assert "exceeds" in body["error"]


def test_slow_upstream_times_out_gracefully(client, relaxed_guard, monkeypatch):
    import time

    monkeypatch.setattr(url_guard, "FETCH_TIMEOUT", (1, 1))

    def slow(request):
        time.sleep(3)
        from werkzeug.wrappers import Response

        return Response("late")

    relaxed_guard.expect_request("/slow").respond_with_handler(slow)
    t0 = time.monotonic()
    resp = client.post("/api/convert/url", json={"url": relaxed_guard.url_for("/slow")})
    assert time.monotonic() - t0 < 10
    assert resp.json()["error"] == "Could not fetch or convert this URL"


def test_http_error_status_is_reported(client, relaxed_guard):
    relaxed_guard.expect_request("/missing").respond_with_data("nope", status=404)
    resp = client.post("/api/convert/url", json={"url": relaxed_guard.url_for("/missing")})
    assert resp.json()["markdown"] is None
