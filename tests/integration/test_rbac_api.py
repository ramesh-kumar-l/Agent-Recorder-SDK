"""Integration tests for Phase 7 RBAC-enforced HTTP API.

Covers: authentication (missing/invalid/valid token), authorization (403 for
wrong role), admin routes (erase, retention-sweep, compliance-export, audit),
and full-lifecycle smoke (record → erase → verify gone). All tests use a live
in-process server on a random OS port.
"""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest

import agent_recorder as ar
from agent_recorder.application.config import Config
from agent_recorder.server.app import create_server

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_VIEWER_TOKEN = "viewer-tok-001"
_ADMIN_TOKEN = "admin-tok-001"

_AUTH_CONFIG = {
    "auth_enabled": True,
    "auth_tokens": {
        _VIEWER_TOKEN: {"id": "alice", "roles": ["viewer"]},
        _ADMIN_TOKEN: {"id": "root", "roles": ["admin"]},
    },
}


def _make_config(path: str, **overrides: Any) -> Config:
    return Config(path=path, **{**_AUTH_CONFIG, **overrides})  # type: ignore[arg-type]


def _seed(path: str) -> str:
    """Record one trace, return its id."""
    ar.reset()
    ar.configure(path=path)
    with ar.record("test-agent") as t:
        t.set_output(answer="ok")
    trace_id = str(t.trace_id)
    ar.reset()
    return trace_id


def _request(
    url: str,
    *,
    method: str = "GET",
    token: str | None = None,
) -> tuple[int, dict[str, Any]]:
    req = urllib.request.Request(url, method=method)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            body: dict[str, Any] = json.load(resp)
            return resp.status, body
    except urllib.error.HTTPError as exc:
        body = json.load(exc)
        return exc.code, body


# ---------------------------------------------------------------------------
# Fixture: live server with auth enabled
# ---------------------------------------------------------------------------


@pytest.fixture()
def auth_server(tmp_path: Path) -> Iterator[tuple[str, str]]:
    path = str(tmp_path / ".agent-recorder")
    trace_id = _seed(path)
    config = _make_config(path)
    server = create_server(path=path, host="127.0.0.1", port=0, config=config)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    base = f"http://{host}:{port}"
    try:
        yield base, trace_id
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


# ---------------------------------------------------------------------------
# Public routes
# ---------------------------------------------------------------------------


def test_health_is_public(auth_server: tuple[str, str]) -> None:
    base, _ = auth_server
    status, body = _request(f"{base}/api/health")
    assert status == 200
    assert body["status"] == "ok"


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------


def test_unauthenticated_request_gets_401(auth_server: tuple[str, str]) -> None:
    base, _ = auth_server
    status, body = _request(f"{base}/api/traces")
    assert status == 401
    assert "error" in body


def test_wrong_token_gets_401(auth_server: tuple[str, str]) -> None:
    base, _ = auth_server
    status, body = _request(f"{base}/api/traces", token="bad-token")
    assert status == 401


def test_valid_viewer_token_gets_200(auth_server: tuple[str, str]) -> None:
    base, _ = auth_server
    status, body = _request(f"{base}/api/traces", token=_VIEWER_TOKEN)
    assert status == 200
    assert "traces" in body


# ---------------------------------------------------------------------------
# Authorization
# ---------------------------------------------------------------------------


def test_viewer_cannot_access_audit(auth_server: tuple[str, str]) -> None:
    """Viewer lacks ADMIN permission — audit endpoint must return 403."""
    base, _ = auth_server
    status, body = _request(f"{base}/api/audit", token=_VIEWER_TOKEN)
    assert status == 403
    assert "error" in body


def test_viewer_cannot_erase(auth_server: tuple[str, str]) -> None:
    base, trace_id = auth_server
    status, body = _request(
        f"{base}/api/traces/{trace_id}", method="DELETE", token=_VIEWER_TOKEN
    )
    assert status == 403


def test_viewer_cannot_trigger_retention_sweep(auth_server: tuple[str, str]) -> None:
    base, _ = auth_server
    status, _ = _request(
        f"{base}/api/admin/retention/sweep", method="POST", token=_VIEWER_TOKEN
    )
    assert status == 403


def test_viewer_cannot_trigger_compliance_export(auth_server: tuple[str, str]) -> None:
    base, _ = auth_server
    status, _ = _request(
        f"{base}/api/admin/export", method="POST", token=_VIEWER_TOKEN
    )
    assert status == 403


# ---------------------------------------------------------------------------
# Admin routes (happy paths)
# ---------------------------------------------------------------------------


def test_admin_can_read_audit_log(auth_server: tuple[str, str]) -> None:
    base, trace_id = auth_server
    # First, make a request to generate an audit event.
    _request(f"{base}/api/traces/{trace_id}", token=_ADMIN_TOKEN)
    status, body = _request(f"{base}/api/audit", token=_ADMIN_TOKEN)
    assert status == 200
    assert isinstance(body["events"], list)


def test_admin_can_erase_trace(auth_server: tuple[str, str]) -> None:
    base, trace_id = auth_server
    status, body = _request(
        f"{base}/api/traces/{trace_id}", method="DELETE", token=_ADMIN_TOKEN
    )
    assert status == 200
    assert body.get("erased") == trace_id

    # Verify it's gone.
    status, _ = _request(f"{base}/api/traces/{trace_id}", token=_ADMIN_TOKEN)
    assert status == 404


def test_admin_can_run_retention_sweep(auth_server: tuple[str, str]) -> None:
    base, _ = auth_server
    status, body = _request(
        f"{base}/api/admin/retention/sweep", method="POST", token=_ADMIN_TOKEN
    )
    assert status == 200
    assert "scanned" in body
    assert "deleted_count" in body


def test_admin_can_run_compliance_export(auth_server: tuple[str, str]) -> None:
    base, _ = auth_server
    status, body = _request(
        f"{base}/api/admin/export", method="POST", token=_ADMIN_TOKEN
    )
    assert status == 200
    assert "output" in body
    assert "manifest" in body
    manifest = body["manifest"]
    assert manifest["trace_count"] >= 0


# ---------------------------------------------------------------------------
# Erase missing trace
# ---------------------------------------------------------------------------


def test_erase_missing_trace_gets_404(auth_server: tuple[str, str]) -> None:
    base, _ = auth_server
    status, body = _request(
        f"{base}/api/traces/nonexistent-id", method="DELETE", token=_ADMIN_TOKEN
    )
    assert status == 404
    assert "error" in body


# ---------------------------------------------------------------------------
# Auth disabled (backward compat: anonymous = admin)
# ---------------------------------------------------------------------------


@pytest.fixture()
def noauth_server(tmp_path: Path) -> Iterator[tuple[str, str]]:
    path = str(tmp_path / ".agent-recorder")
    trace_id = _seed(path)
    server = create_server(path=path, host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    base = f"http://{host}:{port}"
    try:
        yield base, trace_id
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_no_auth_allows_all_routes(noauth_server: tuple[str, str]) -> None:
    """Auth-off mode: anonymous principal has full access (Phase 6 compat)."""
    base, trace_id = noauth_server
    status, body = _request(f"{base}/api/traces")
    assert status == 200
    assert "traces" in body

    # Admin routes accessible without token when auth is off.
    status, body = _request(
        f"{base}/api/admin/retention/sweep", method="POST"
    )
    assert status == 200
