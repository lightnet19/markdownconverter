"""Phase 5: observability, audio policy, self-hosted assets, deployment files."""

import json
import logging
import re
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from backend import config
from backend.app import app
from backend.observability import JsonFormatter, reset_metrics

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"


@pytest.fixture
def client():
    reset_metrics()
    return TestClient(app)


# ------------------------------------------------------------------ audio policy
def test_audio_converter_removed_by_default():
    from backend.deps import get_markitdown

    names = {type(c.converter).__name__ for c in get_markitdown()._converters}
    assert "AudioConverter" not in names
    assert "PdfConverter" in names


@pytest.mark.parametrize("name", ["clip.mp3", "clip.WAV", "clip.m4a", "clip.mp4"])
def test_audio_upload_is_rejected_with_clear_error(client, name):
    r = client.post("/api/convert/file", files={"files": (name, b"x", "application/octet-stream")})
    item = r.json()[0]
    assert item["markdown"] is None
    assert "audio transcription is disabled" in item["error"].lower()


def test_policy_keeps_audio_when_enabled(monkeypatch):
    from markitdown import MarkItDown

    from backend import deps

    monkeypatch.setattr(config, "ENABLE_AUDIO", True)
    md = deps._apply_policy(MarkItDown(enable_plugins=False))
    assert "AudioConverter" in {type(c.converter).__name__ for c in md._converters}


# ------------------------------------------------------------------ logging
def test_json_formatter_outputs_valid_json_with_extras():
    rec = logging.LogRecord("markitdown.access", logging.INFO, __file__, 1, "request", (), None)
    rec.status = 200
    rec.route = "/api/convert/file"
    data = json.loads(JsonFormatter().format(rec))
    assert data["msg"] == "request" and data["status"] == 200
    assert data["route"] == "/api/convert/file" and "request_id" in data


def test_access_log_has_no_filename_content_or_ip(client, caplog):
    caplog.set_level(logging.INFO, logger="markitdown.access")
    secret_name = "very-secret-report-name.txt"
    r = client.post(
        "/api/convert/file?token=abc123",
        files={"files": (secret_name, b"TOP SECRET BODY", "text/plain")},
    )
    assert r.status_code == 200
    # An LLM header must never reach the logs either (rejected here: private base URL -> 422).
    bad = client.post(
        "/api/convert/file",
        files={"files": ("a.txt", b"x", "text/plain")},
        headers={
            "X-LLM-API-Key": "sk-should-not-appear-1234",
            "X-LLM-Base-URL": "http://10.0.0.1/",
        },
    )
    assert bad.status_code == 422
    lines = [rec for rec in caplog.records if rec.name == "markitdown.access"]
    assert len(lines) == 2, "access log line missing"
    rec = lines[0]
    assert rec.status == 200 and rec.route == "/api/convert/file" and rec.duration_ms >= 0
    everything = " ".join(JsonFormatter().format(r) for r in lines) + " " + caplog.text
    for forbidden in (
        secret_name,
        "TOP SECRET",
        "abc123",
        "sk-should-not",
        "testclient",
        "10.0.0.1",
    ):
        assert forbidden not in everything, forbidden


def test_uvicorn_access_log_is_disabled_and_dockerfile_agrees():
    assert logging.getLogger("uvicorn.access").disabled is True
    assert "--no-access-log" in (ROOT / "Dockerfile").read_text()


def test_unknown_api_paths_do_not_create_metric_labels(client, monkeypatch):
    monkeypatch.setattr(config, "METRICS_TOKEN", "t")
    for i in range(5):
        client.get(f"/api/does-not-exist-{i}")
    text = client.get("/metrics", headers={"Authorization": "Bearer t"}).text
    assert "does-not-exist" not in text and 'route="/api/{rest:path}"' in text


def test_health_is_not_logged(client, caplog):
    caplog.set_level(logging.INFO, logger="markitdown.access")
    client.get("/api/health")
    assert not [r for r in caplog.records if r.name == "markitdown.access"]


# ------------------------------------------------------------------ metrics
def test_metrics_hidden_without_token(client, monkeypatch):
    monkeypatch.setattr(config, "METRICS_TOKEN", "")
    assert client.get("/metrics").status_code == 404
    assert client.get("/metrics", headers={"Authorization": "Bearer "}).status_code == 404


def test_metrics_require_correct_token(client, monkeypatch):
    monkeypatch.setattr(config, "METRICS_TOKEN", "s3cret-token")
    client.get("/api/health")
    assert client.get("/metrics").status_code == 404
    assert client.get("/metrics", headers={"Authorization": "Bearer nope"}).status_code == 404
    ok = client.get("/metrics", headers={"Authorization": "Bearer s3cret-token"})
    assert ok.status_code == 200
    assert 'markitdown_http_requests_total{route="/api/health",status="200"}' in ok.text
    assert "markitdown_http_request_duration_seconds_count" in ok.text


# ------------------------------------------------------------------ privacy / third parties
def test_csp_has_no_third_party_hosts(client):
    r = client.get("/api/health")
    csp = (
        r.headers.get("content-security-policy") or r.headers["content-security-policy-report-only"]
    )
    assert "googleapis" not in csp and "gstatic" not in csp
    assert "'unsafe-inline'" not in csp


def test_pages_reference_no_external_hosts():
    for page in ("index.html", "privacy.html"):
        html = (FRONTEND / page).read_text(encoding="utf-8")
        for host in ("fonts.googleapis.com", "fonts.gstatic.com", "cdn.jsdelivr.net", "unpkg.com"):
            assert host not in html, (page, host)


def test_font_files_referenced_by_css_exist():
    css = (FRONTEND / "css" / "fonts.css").read_text()
    urls = re.findall(r"url\('(/fonts/[^']+)'\)", css)
    assert len(urls) == 4
    for u in urls:
        assert (FRONTEND / u.lstrip("/")).stat().st_size > 1000


def test_privacy_page_and_security_txt_served(client):
    p = client.get("/privacy.html")
    assert p.status_code == 200 and "Privacy" in p.text and "Privasi" in p.text
    s = client.get("/.well-known/security.txt")
    assert s.status_code == 200 and "Contact:" in s.text and "Expires:" in s.text
    assert 'href="/privacy.html"' in (FRONTEND / "index.html").read_text(encoding="utf-8")


def test_privacy_page_matches_defaults():
    # The page promises audio is off by default and that IPs are not logged: keep it true.
    assert config.ENABLE_AUDIO is False
    text = (FRONTEND / "privacy.html").read_text(encoding="utf-8")
    assert "ENABLE_AUDIO=true" in text and "IP addresses" in text


def test_no_misleading_zero_disk_claims():
    for rel in ("README.md", "frontend/llms.txt", "frontend/index.html"):
        text = (ROOT / rel).read_text(encoding="utf-8")
        assert "never written to disk" not in text and "Zero Storage" not in text, rel
        assert "No files are written to disk" not in text, rel


# ------------------------------------------------------------------ assets
def test_image_assets_have_right_format_and_size():
    PIL = pytest.importorskip("PIL.Image")
    og = FRONTEND / "img" / "og-banner.jpg"
    icon = FRONTEND / "img" / "icon-180.png"
    assert og.stat().st_size <= 200_000 and icon.stat().st_size <= 20_000
    with PIL.open(og) as im:
        assert im.format == "JPEG" and im.size == (1200, 630)
    with PIL.open(icon) as im:
        assert im.format == "PNG" and im.size == (180, 180)
    with PIL.open(FRONTEND / "favicon.ico") as im:
        assert im.format == "ICO"
    assert (FRONTEND / "img" / "favicon.svg").read_text().lstrip().startswith("<svg")


def test_index_has_no_keywords_meta_and_valid_icon_refs():
    html = (FRONTEND / "index.html").read_text(encoding="utf-8")
    assert 'name="keywords"' not in html
    for ref in re.findall(
        r'(?:href|content)="(?:https://markitdown\.my\.id)?(/(?:img|favicon)[^"]*)"', html
    ):
        assert (FRONTEND / ref.lstrip("/")).exists(), ref


def test_sitemap_has_no_stale_lastmod():
    assert "lastmod" not in (FRONTEND / "sitemap.xml").read_text()


# ------------------------------------------------------------------ deployment files
def test_render_blueprint_is_sane():
    cfg = yaml.safe_load((ROOT / "render.yaml").read_text())
    svc = cfg["services"][0]
    assert "repo" not in svc and svc["runtime"] == "docker" and svc["branch"] == "main"
    env = {e["key"]: e for e in svc["envVars"]}
    assert env["LLM_API_KEY"].get("sync") is False and "value" not in env["LLM_API_KEY"]
    assert env["EXPOSE_DOCS"]["value"] == "false" and env["TRUSTED_PROXY_HOPS"]["value"] == "1"


def test_compose_files_are_valid_and_hardened():
    base = yaml.safe_load((ROOT / "compose.yaml").read_text())["services"]["app"]
    assert base["read_only"] is True and "volumes" not in base
    assert "ALL" in base["cap_drop"] and base["mem_limit"]
    dev = yaml.safe_load((ROOT / "compose.dev.yaml").read_text())["services"]["app"]
    assert "--reload" in dev["command"]
    assert not (ROOT / "docker-compose.yml").exists()


def test_dockerfile_runs_non_root_with_hashes_and_dockerignore_is_tracked():
    df = (ROOT / "Dockerfile").read_text()
    assert "USER app" in df and "--require-hashes" in df and "HEALTHCHECK" in df
    assert "gcc" not in df
    ignore = (ROOT / ".dockerignore").read_text().split()
    assert ".git" in ignore and ".env" in ignore and "tests" in ignore
    assert ".dockerignore" not in (ROOT / ".gitignore").read_text().split()


def test_governance_files_exist():
    assert "@" in (ROOT / ".github" / "CODEOWNERS").read_text()
    assert "Checklist keamanan" in (ROOT / ".github" / "pull_request_template.md").read_text()
