"""Shared fixtures. Tests must not need outbound network access."""

import os
import socket

import pytest

# Default tests to in-process conversion so monkeypatching works; process mode has its own tests.
os.environ.setdefault("CONVERT_MODE", "thread")

_REAL_GETADDRINFO = socket.getaddrinfo
FAKE_PUBLIC_HOSTS = {"example.com", "example.org", "files.example.com", "api.openai.com"}


@pytest.fixture
def fake_dns(monkeypatch):
    """Resolve a few well-known test hostnames to a public IP; leave IP literals real."""

    def fake(host, port, *args, **kwargs):
        if isinstance(host, str) and host.lower() in FAKE_PUBLIC_HOSTS:
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port))]
        return _REAL_GETADDRINFO(host, port, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", fake)


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    from backend.app import _request_log

    _request_log.clear()
    yield
    _request_log.clear()
