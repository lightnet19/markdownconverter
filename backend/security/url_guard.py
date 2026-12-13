"""SSRF protection: validate that URLs resolve only to public addresses."""

import ipaddress
import os
import re
import socket
from urllib.parse import urljoin, urlsplit

import requests
from requests.adapters import HTTPAdapter
from urllib3.connection import HTTPConnection, HTTPSConnection
from urllib3.connectionpool import HTTPConnectionPool, HTTPSConnectionPool
from urllib3.exceptions import NameResolutionError, NewConnectionError
from urllib3.poolmanager import PoolManager
from urllib3.util import connection as urllib3_connection

from .. import config

ALLOWED_SCHEMES = {"http", "https"}
ALLOWED_PORTS = {
    int(p) for p in os.getenv("URL_ALLOWED_PORTS", "80,443,8080,8443").split(",") if p.strip()
}
MAX_URL_LENGTH = 2048
FETCH_TIMEOUT = (5, 20)  # (connect, read) seconds
MAX_REDIRECTS = 5


class UnsafeURLError(ValueError):
    """Raised when a URL is malformed or points to a non-public destination.

    `code` is a stable identifier the UI translates (the message stays English for API clients).
    """

    def __init__(self, message: str, code: str = "URL_BLOCKED") -> None:
        super().__init__(message)
        self.code = code


class ResponseTooLargeError(ValueError):
    """Raised when a fetched document exceeds the configured size limit."""

    code = "URL_TOO_LARGE"

    def __init__(self, limit: int) -> None:
        super().__init__(f"Remote document exceeds {limit // (1024 * 1024)}MB limit")
        self.params: dict[str, object] = {"max_mb": limit // (1024 * 1024)}


def _limit_response(resp: requests.Response, limit: int) -> requests.Response:
    """Abort if the body is larger than `limit` bytes (checked up front and while streaming)."""
    declared = resp.headers.get("Content-Length", "")
    if declared.isdigit() and int(declared) > limit:
        resp.close()
        raise ResponseTooLargeError(limit)

    original = resp.iter_content

    def limited(chunk_size=1, decode_unicode=False):
        total = 0
        for chunk in original(chunk_size=chunk_size, decode_unicode=decode_unicode):
            total += len(chunk)
            if total > limit:
                resp.close()
                raise ResponseTooLargeError(limit)
            yield chunk

    resp.iter_content = limited  # type: ignore[method-assign]
    return resp


def _is_public(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip.is_global and not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def resolve_public_ips(host: str, port: int) -> list[str]:
    """Resolve host and ensure every returned address is public."""
    try:
        infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except (socket.gaierror, UnicodeError) as e:
        raise UnsafeURLError("Host cannot be resolved", "URL_UNRESOLVED") from e
    # De-duplicate but keep the resolver's order (it encodes the OS's address-family preference).
    ips = list(dict.fromkeys(str(info[4][0]).split("%")[0] for info in infos))
    if not ips or not all(_is_public(ipaddress.ip_address(ip)) for ip in ips):
        raise UnsafeURLError("URL points to a non-public address", "URL_NON_PUBLIC")
    return ips


def validate_public_url(url: str, *, schemes: set[str] | None = None) -> str:
    """Validate a URL and return it stripped, or raise UnsafeURLError."""
    url = url.strip()
    if not url or len(url) > MAX_URL_LENGTH or re.search(r"[\x00-\x20\x7f]", url):
        raise UnsafeURLError("URL must have a valid host", "URL_INVALID")
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError as e:
        raise UnsafeURLError("URL must have a valid host", "URL_INVALID") from e
    scheme = parts.scheme.lower()
    if scheme not in (schemes or ALLOWED_SCHEMES):
        raise UnsafeURLError("Only http and https URLs are allowed", "URL_SCHEME")
    if parts.username or parts.password:
        raise UnsafeURLError("Credentials in URL are not allowed", "URL_CREDENTIALS")
    host = (parts.hostname or "").rstrip(".").lower()
    if not host:
        raise UnsafeURLError("URL must have a valid host", "URL_INVALID")
    port = port or (443 if scheme == "https" else 80)
    if port not in ALLOWED_PORTS:
        raise UnsafeURLError("Port not allowed", "URL_PORT")
    resolve_public_ips(host, port)
    return url


# ---------------------------------------------------------------------------
# DNS pinning: validate the addresses we actually connect to
# ---------------------------------------------------------------------------
# A pre-flight check alone leaves a time-of-check/time-of-use gap: a hostile DNS server can answer
# with a public address for the check and a private one for the connection (DNS rebinding). These
# connection classes resolve the host once, require every answer to be public, and connect to that
# exact IP. TLS still verifies the certificate against the original hostname (only the socket
# target changes; `self.host` is untouched), and the Host header is unchanged.
def _connect_pinned(conn: HTTPConnection):
    host = conn._dns_host
    try:
        ips = resolve_public_ips(host, conn.port)  # raises UnsafeURLError for non-public answers
    except UnsafeURLError as e:
        if "resolved" in str(e):
            raise NameResolutionError(conn.host, conn, socket.gaierror(str(e))) from e
        raise
    last: OSError | None = None
    for ip in ips:
        try:
            return urllib3_connection.create_connection(
                (ip, conn.port),
                conn.timeout,
                source_address=conn.source_address,
                socket_options=conn.socket_options,
            )
        except OSError as e:  # try the next validated address
            last = e
    raise NewConnectionError(conn, f"Failed to establish a new connection: {last}")


class PinnedHTTPConnection(HTTPConnection):
    def _new_conn(self):
        return _connect_pinned(self)


class PinnedHTTPSConnection(HTTPSConnection):
    def _new_conn(self):
        return _connect_pinned(self)


class PinnedHTTPConnectionPool(HTTPConnectionPool):
    ConnectionCls = PinnedHTTPConnection


class PinnedHTTPSConnectionPool(HTTPSConnectionPool):
    ConnectionCls = PinnedHTTPSConnection


class PinnedAdapter(HTTPAdapter):
    def init_poolmanager(self, connections, maxsize, block=False, **pool_kwargs):
        self._pool_connections = connections
        self._pool_maxsize = maxsize
        self._pool_block = block
        self.poolmanager = PoolManager(
            num_pools=connections, maxsize=maxsize, block=block, **pool_kwargs
        )
        self.poolmanager.pool_classes_by_scheme = {
            "http": PinnedHTTPConnectionPool,
            "https": PinnedHTTPSConnectionPool,
        }


class SafeSession(requests.Session):
    """requests.Session that validates every request and redirect target, and pins connections."""

    def __init__(self) -> None:
        super().__init__()
        self.max_redirects = MAX_REDIRECTS
        # Environment proxies would make us connect to the proxy instead of the validated target.
        self.trust_env = False
        adapter = PinnedAdapter()
        self.mount("http://", adapter)
        self.mount("https://", adapter)

    def request(self, method, url, **kwargs):
        validate_public_url(str(url))
        kwargs.setdefault("timeout", FETCH_TIMEOUT)
        resp = super().request(method, url, **kwargs)
        return _limit_response(resp, config.MAX_URL_RESPONSE_BYTES)

    def get_redirect_target(self, resp):
        target = super().get_redirect_target(resp)
        if target:
            validate_public_url(urljoin(resp.url, target))
        return target
