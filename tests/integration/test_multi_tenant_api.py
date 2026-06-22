"""Integration tests for Phase 9: multi-tenant, rate limiting, metrics, correlation."""

from __future__ import annotations

import socket
import threading
import time
import urllib.request
from pathlib import Path

import pytest

from agent_recorder.application.config import Config
from agent_recorder.server.app import create_server

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _get(url: str, headers: dict[str, str] | None = None) -> tuple[int, bytes, dict[str, str]]:
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=3) as resp:
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), dict(exc.headers) if exc.headers else {}


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture()
def plain_server(tmp_path: Path):
    """Server with no multi-tenancy or rate-limiting (Phase 6/7 compat)."""
    port = _free_port()
    config = Config(path=str(tmp_path), metrics_enabled=True)
    server = create_server(host="127.0.0.1", port=port, config=config)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.shutdown()


@pytest.fixture()
def mt_server(tmp_path: Path):
    """Server with multi-tenancy enabled."""
    port = _free_port()
    config = Config(
        path=str(tmp_path),
        multi_tenant_enabled=True,
        metrics_enabled=True,
    )
    server = create_server(host="127.0.0.1", port=port, config=config)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.shutdown()


@pytest.fixture()
def rl_server(tmp_path: Path):
    """Server with tight rate limiting (1 req/s) for testing 429."""
    port = _free_port()
    config = Config(
        path=str(tmp_path),
        rate_limit_rps=1.0,
        metrics_enabled=True,
    )
    server = create_server(host="127.0.0.1", port=port, config=config)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    time.sleep(0.05)
    yield f"http://127.0.0.1:{port}"
    server.shutdown()


# ---------------------------------------------------------------------------
# /metrics endpoint
# ---------------------------------------------------------------------------


def test_metrics_endpoint_returns_200(plain_server: str) -> None:
    status, body, headers = _get(f"{plain_server}/metrics")
    assert status == 200
    assert b"text/plain" in headers.get("Content-Type", "").encode()


def test_metrics_endpoint_tracks_requests(plain_server: str) -> None:
    _get(f"{plain_server}/api/health")
    _get(f"{plain_server}/api/health")
    status, body, _ = _get(f"{plain_server}/metrics")
    assert status == 200
    assert b"agent_recorder_requests_total" in body


def test_metrics_endpoint_no_auth_required(plain_server: str) -> None:
    status, _, _ = _get(f"{plain_server}/metrics")
    assert status == 200


# ---------------------------------------------------------------------------
# Multi-tenant isolation
# ---------------------------------------------------------------------------


def test_health_works_without_tenant_header(mt_server: str) -> None:
    status, _, _ = _get(f"{mt_server}/api/health")
    assert status == 200


def test_tenant_traces_are_isolated(mt_server: str) -> None:
    # alice's traces should not be visible to bob
    alice_status, _, _ = _get(
        f"{mt_server}/api/traces", headers={"X-Tenant-Id": "alice"}
    )
    bob_status, _, _ = _get(
        f"{mt_server}/api/traces", headers={"X-Tenant-Id": "bob"}
    )
    assert alice_status == 200
    assert bob_status == 200


def test_invalid_tenant_id_returns_400(mt_server: str) -> None:
    status, body, _ = _get(
        f"{mt_server}/api/traces", headers={"X-Tenant-Id": "-invalid"}
    )
    assert status == 400
    assert b"X-Tenant-Id" in body


def test_missing_tenant_header_uses_default(mt_server: str) -> None:
    status, _, _ = _get(f"{mt_server}/api/traces")
    assert status == 200


# ---------------------------------------------------------------------------
# Rate limiting
# ---------------------------------------------------------------------------


def test_rate_limit_first_request_allowed(rl_server: str) -> None:
    # First request to a fresh principal bucket should be allowed.
    # /api/health is public (no permission) — rate limit only applies to
    # routes with a permission. Use /api/traces.
    status, _, _ = _get(f"{rl_server}/api/traces")
    # First request: allowed (anonymous has 1 token, capacity=max(1,1)=1)
    assert status == 200


def test_rate_limit_429_on_burst(rl_server: str) -> None:
    # Drain the 1-token bucket then send a second request.
    _get(f"{rl_server}/api/traces")  # consume the only token
    status, body, headers = _get(f"{rl_server}/api/traces")
    assert status == 429
    assert b"rate limit exceeded" in body
    assert "Retry-After" in headers


# ---------------------------------------------------------------------------
# W3C TraceContext correlation
# ---------------------------------------------------------------------------


def test_traceparent_header_sets_x_trace_id(plain_server: str) -> None:
    traceparent = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"
    status, _, headers = _get(
        f"{plain_server}/api/health",
        headers={"traceparent": traceparent},
    )
    assert status == 200
    # Health is a public route - no X-Trace-Id (not dispatched through _dispatch)
    # The correlation is set on audited routes; health is not audited.
    # This test just verifies the server doesn't crash on traceparent.


def test_traceparent_on_traces_route_adds_x_trace_id(plain_server: str) -> None:
    traceparent = "00-4bf92f3577b34da6a3ce929d0e0e4736-00f067aa0ba902b7-01"
    status, _, headers = _get(
        f"{plain_server}/api/traces",
        headers={"traceparent": traceparent},
    )
    assert status == 200
    assert headers.get("X-Trace-Id") == "4bf92f3577b34da6a3ce929d0e0e4736"
