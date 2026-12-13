"""DNS pinning (F1-02): the address we connect to is the address that was validated."""

import socket

import pytest

from backend.security import url_guard
from backend.security.url_guard import (
    PinnedHTTPConnection,
    PinnedHTTPSConnection,
    SafeSession,
    UnsafeURLError,
)

PUBLIC = "93.184.216.34"


def _fake_dns(monkeypatch, answers):
    """answers: {host: [ip, ...]} or {host: callable(call_no) -> [ip, ...]}; counts calls per host."""
    calls: dict[str, int] = {}
    real = socket.getaddrinfo

    def fake(host, port, *args, **kwargs):
        if isinstance(host, str) and host in answers:
            n = calls[host] = calls.get(host, 0) + 1
            ips = answers[host](n) if callable(answers[host]) else answers[host]
            family = socket.AF_INET6 if ":" in ips[0] else socket.AF_INET
            return [(family, socket.SOCK_STREAM, 6, "", (ip, port)) for ip in ips]
        return real(host, port, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", fake)
    return calls


def test_rebinding_between_check_and_connect_is_blocked(monkeypatch, httpserver):
    monkeypatch.setattr(url_guard, "ALLOWED_PORTS", {httpserver.port})
    # 1st answer (pre-flight check) is public, later answers point at the loopback server.
    calls = _fake_dns(
        monkeypatch, {"rebind.example": lambda n: [PUBLIC] if n == 1 else ["127.0.0.1"]}
    )
    httpserver.expect_request("/secret").respond_with_data("INTERNAL SECRET")
    with pytest.raises(UnsafeURLError):
        SafeSession().get(f"http://rebind.example:{httpserver.port}/secret")
    assert calls["rebind.example"] >= 2  # check + connect both resolved
    assert httpserver.log == []  # nothing ever reached the internal server


def test_pinned_connection_rejects_private_answers_directly(monkeypatch):
    _fake_dns(monkeypatch, {"internal.example": ["10.0.0.5"]})
    with pytest.raises(UnsafeURLError):
        PinnedHTTPConnection("internal.example", 80)._new_conn()
    _fake_dns(monkeypatch, {"mixed.example": [PUBLIC, "169.254.169.254"]})
    with pytest.raises(UnsafeURLError):
        PinnedHTTPConnection("mixed.example", 80)._new_conn()


def test_unresolvable_host_raises_a_name_resolution_error(monkeypatch):
    from urllib3.exceptions import NameResolutionError

    def boom(*a, **k):
        raise socket.gaierror("no such host")

    monkeypatch.setattr(socket, "getaddrinfo", boom)
    with pytest.raises(NameResolutionError):
        PinnedHTTPConnection("nonexistent.example", 80)._new_conn()


def test_connects_to_validated_ip_but_keeps_hostname_for_tls(monkeypatch):
    seen = {}

    def fake_create(address, timeout=None, source_address=None, socket_options=None):
        seen["address"] = address
        return object()

    monkeypatch.setattr(url_guard.urllib3_connection, "create_connection", fake_create)
    _fake_dns(monkeypatch, {"secure.example": [PUBLIC]})
    conn = PinnedHTTPSConnection("secure.example", 443)
    conn._new_conn()
    assert seen["address"] == (PUBLIC, 443)  # socket goes to the pinned IP ...
    assert conn.host == "secure.example"  # ... SNI/certificate check still use the hostname


def test_falls_back_to_next_validated_address(monkeypatch):
    attempts = []

    def fake_create(address, timeout=None, source_address=None, socket_options=None):
        attempts.append(address[0])
        if address[0] == "93.184.216.34":
            raise OSError("refused")
        return "socket"

    monkeypatch.setattr(url_guard.urllib3_connection, "create_connection", fake_create)
    _fake_dns(monkeypatch, {"multi.example": [PUBLIC, "8.8.8.8"]})
    assert PinnedHTTPConnection("multi.example", 80)._new_conn() == "socket"
    assert attempts == [PUBLIC, "8.8.8.8"]


def test_all_addresses_failing_raises_connection_error(monkeypatch):
    from urllib3.exceptions import NewConnectionError

    def fake_create(*a, **k):
        raise OSError("refused")

    monkeypatch.setattr(url_guard.urllib3_connection, "create_connection", fake_create)
    _fake_dns(monkeypatch, {"down.example": [PUBLIC]})
    with pytest.raises(NewConnectionError):
        PinnedHTTPConnection("down.example", 80)._new_conn()


def test_end_to_end_request_keeps_host_header_and_ignores_env_proxy(monkeypatch, httpserver):
    """Real socket to a local server; the guard treats the loopback address as public."""
    monkeypatch.setattr(url_guard, "ALLOWED_PORTS", {httpserver.port})
    monkeypatch.setattr(url_guard, "_is_public", lambda ip: True)
    _fake_dns(monkeypatch, {"app.example": ["127.0.0.1"]})
    # An environment proxy must not be used (it would bypass the pinned target).
    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:9")
    monkeypatch.setenv("http_proxy", "http://127.0.0.1:9")
    httpserver.expect_request("/x").respond_with_data("ok")
    session = SafeSession()
    assert session.trust_env is False
    resp = session.get(f"http://app.example:{httpserver.port}/x")
    assert resp.status_code == 200 and resp.text == "ok"
    assert httpserver.log[0][0].host == f"app.example:{httpserver.port}"


def test_adapters_are_mounted_for_both_schemes():
    s = SafeSession()
    for scheme in ("http://", "https://"):
        assert type(s.get_adapter(scheme + "x.example")).__name__ == "PinnedAdapter"


# ---------------------------------------------------------------- real TLS with a pinned address
def _self_signed(tmp_path, hostname):
    import datetime
    import ipaddress

    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    key = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, hostname)])
    now = datetime.datetime.now(datetime.UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=5))
        .not_valid_after(now + datetime.timedelta(days=1))
        .add_extension(
            x509.SubjectAlternativeName(
                [x509.DNSName(hostname), x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]
            ),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    cert_path, key_path = tmp_path / "cert.pem", tmp_path / "key.pem"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    return str(cert_path), str(key_path)


@pytest.fixture
def tls_server(tmp_path):
    import http.server
    import ssl
    import threading

    cert, key = _self_signed(tmp_path, "tls.example")

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = b"secure ok"
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert, key)
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield srv.server_address[1], cert
    srv.shutdown()
    srv.server_close()


def test_https_to_pinned_ip_still_verifies_the_hostname(monkeypatch, tls_server):
    port, cert = tls_server
    monkeypatch.setattr(url_guard, "ALLOWED_PORTS", {port})
    monkeypatch.setattr(url_guard, "_is_public", lambda ip: True)  # loopback stands in for "public"
    _fake_dns(monkeypatch, {"tls.example": ["127.0.0.1"], "other.example": ["127.0.0.1"]})
    session = SafeSession()
    session.verify = cert  # trust only the test certificate
    resp = session.get(f"https://tls.example:{port}/")
    assert resp.status_code == 200 and resp.text == "secure ok"  # name matches the certificate
    # Same pinned IP, but the certificate is not valid for this hostname: must be rejected.
    import requests

    with pytest.raises(requests.exceptions.SSLError):
        session.get(f"https://other.example:{port}/")
