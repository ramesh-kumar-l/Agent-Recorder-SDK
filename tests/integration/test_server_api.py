"""HTTP API: handler-level checks plus one live-server round trip.

The handlers carry the contract; the live test proves routing, JSON encoding,
CORS and error mapping over a real socket. See project-memory-bank/13-api-contracts.md.
"""

from __future__ import annotations

import json
import threading
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest

import agent_recorder as ar
from agent_recorder.server.app import create_server
from agent_recorder.server.handlers import (
    build_context,
    get_diff,
    get_rca,
    get_replay,
    get_trace,
    list_snapshots,
    list_traces,
)


def _seed(path: str) -> tuple[str, str, str]:
    """Record a failing trace, a clean trace and a snapshot into ``path``."""
    ar.reset()
    ar.configure(path=path)
    try:
        with ar.record("support-agent.run", input={"q": "where is my order?"}) as bad:
            with bad.span("retrieval", name="vector.search") as r:
                r.set(result_count=0)
            with bad.span("tool", name="order_lookup"):
                raise RuntimeError("upstream 503")
    except RuntimeError:
        pass
    with ar.record("support-agent.run") as good:
        with good.span("llm", name="openai.chat") as llm:
            llm.set(token_usage={"prompt": 10, "completion": 4})
        good.set_output(answer="done")
    snap = ar.snapshot("support-agent.run", env={"region": "us-east-1"})
    bad_id, good_id, snap_id = str(bad.trace_id), str(good.trace_id), str(snap.snapshot_id)
    ar.reset()
    return bad_id, good_id, snap_id


def test_handlers_serve_every_use_case(tmp_path: Path) -> None:
    path = str(tmp_path / ".agent-recorder")
    bad_id, good_id, snap_id = _seed(path)
    ctx = build_context(path)

    status, body = list_traces(ctx, {}, {})
    assert status == 200
    assert {t["trace_id"] for t in body["traces"]} == {bad_id, good_id}

    status, body = get_trace(ctx, {"id": bad_id}, {})
    assert status == 200 and body["trace_id"] == bad_id

    status, body = get_replay(ctx, {"id": good_id}, {})
    assert status == 200 and body["source_trace_id"] == good_id

    status, body = get_rca(ctx, {"id": bad_id}, {})
    assert status == 200 and body["root_cause"]["name"] == "order_lookup"

    status, body = get_diff(ctx, {}, {"left": good_id, "right": bad_id})
    assert status == 200 and "summary" in body

    status, body = list_snapshots(ctx, {}, {})
    assert status == 200
    assert snap_id in {s["snapshot_id"] for s in body["snapshots"]}


def test_handlers_report_missing_and_bad_requests(tmp_path: Path) -> None:
    ctx = build_context(str(tmp_path / ".agent-recorder"))
    status, body = get_trace(ctx, {"id": "missing"}, {})
    assert status == 404 and "error" in body
    status, body = get_diff(ctx, {}, {"left": "only-left"})
    assert status == 400 and "error" in body


@pytest.fixture()
def live_server(tmp_path: Path) -> Iterator[tuple[str, str]]:
    path = str(tmp_path / ".agent-recorder")
    bad_id, _good_id, _snap_id = _seed(path)
    server = create_server(path=path, host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    try:
        yield f"http://{host}:{port}", bad_id
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def _get(url: str) -> dict[str, object]:
    with urllib.request.urlopen(url, timeout=5) as resp:
        assert resp.status == 200
        assert resp.headers["Access-Control-Allow-Origin"] == "*"
        body: dict[str, object] = json.load(resp)
        return body


def test_live_server_round_trip(live_server: tuple[str, str]) -> None:
    base, bad_id = live_server
    assert _get(f"{base}/api/health")["status"] == "ok"

    traces = _get(f"{base}/api/traces")["traces"]
    assert isinstance(traces, list)
    assert bad_id in {t["trace_id"] for t in traces}

    root_cause = _get(f"{base}/api/traces/{bad_id}/rca")["root_cause"]
    assert isinstance(root_cause, dict)
    assert root_cause["name"] == "order_lookup"

    with pytest.raises(urllib.error.HTTPError) as exc:
        urllib.request.urlopen(f"{base}/api/traces/missing", timeout=5)
    assert exc.value.code == 404
