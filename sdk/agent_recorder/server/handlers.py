"""Route handlers for the read-only HTTP API (Phase 6).

The web layer holds no business logic: each handler calls an existing engine
and serializes the result with an existing codec. Handlers return
``(status_code, body_dict)`` and may raise the domain analysis errors
(``ReplayError``/``DiffError``/``RcaError``); the app maps those to 404.
See project-memory-bank/13-api-contracts.md.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from agent_recorder.application.config import (
    Config,
    build_diff_engine,
    build_rca_engine,
    build_recorder,
    build_replay_engine,
    build_snapshot_engine,
)
from agent_recorder.application.diff.engine import DiffEngine
from agent_recorder.application.rca.engine import RcaEngine
from agent_recorder.application.recorder import Recorder
from agent_recorder.application.replay.engine import ReplayEngine
from agent_recorder.application.snapshot.engine import SnapshotEngine
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.replay import ReplayMode
from agent_recorder.domain.trace import Trace
from agent_recorder.serialization.diff_codec import diff_to_dict
from agent_recorder.serialization.json_codec import trace_to_dict
from agent_recorder.serialization.rca_codec import rca_to_dict
from agent_recorder.serialization.replay_codec import replay_to_dict
from agent_recorder.serialization.snapshot_codec import snapshot_to_dict
from agent_recorder.serialization.timefmt import ns_to_iso


@dataclass(frozen=True, slots=True)
class ApiContext:
    """Engines shared across requests, built once per server."""

    recorder: Recorder
    replay_engine: ReplayEngine
    diff_engine: DiffEngine
    snapshot_engine: SnapshotEngine
    rca_engine: RcaEngine


def build_context(path: str) -> ApiContext:
    """Compose all use-case engines against a single trace store path."""
    config = Config(path=path)
    return ApiContext(
        recorder=build_recorder(config),
        replay_engine=build_replay_engine(config),
        diff_engine=build_diff_engine(config),
        snapshot_engine=build_snapshot_engine(config),
        rca_engine=build_rca_engine(config),
    )


Handler = Callable[
    [ApiContext, dict[str, str], dict[str, str]], tuple[int, dict[str, Any]]
]


def _trace_summary(trace: Trace) -> dict[str, Any]:
    return {
        "trace_id": str(trace.trace_id),
        "name": trace.name,
        "status": trace.status.value,
        "started_at": ns_to_iso(trace.started_at),
        "ended_at": None if trace.ended_at is None else ns_to_iso(trace.ended_at),
        "duration_ms": trace.totals.duration_ms,
        "span_count": len(trace.spans),
    }


def health(
    _ctx: ApiContext, _params: dict[str, str], _query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    return 200, {"status": "ok", "service": "agent-recorder"}


def list_traces(
    ctx: ApiContext, _params: dict[str, str], _query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for trace_id in ctx.recorder.list_ids():
        trace = ctx.recorder.get(trace_id)
        if trace is not None:
            items.append(_trace_summary(trace))
    return 200, {"traces": items}


def get_trace(
    ctx: ApiContext, params: dict[str, str], _query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    trace = ctx.recorder.get(TraceId(params["id"]))
    if trace is None:
        return 404, {"error": f"trace not found: {params['id']}"}
    return 200, trace_to_dict(trace)


def get_replay(
    ctx: ApiContext, params: dict[str, str], query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    mode = ReplayMode(query.get("mode", ReplayMode.RECONSTRUCTIVE.value))
    session = ctx.replay_engine.replay(TraceId(params["id"]), mode)
    return 200, replay_to_dict(session)


def get_rca(
    ctx: ApiContext, params: dict[str, str], _query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    report = ctx.rca_engine.analyze(TraceId(params["id"]))
    return 200, rca_to_dict(report)


def get_diff(
    ctx: ApiContext, _params: dict[str, str], query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    left = query.get("left")
    right = query.get("right")
    if not left or not right:
        return 400, {"error": "diff requires 'left' and 'right' query params"}
    result = ctx.diff_engine.diff(TraceId(left), TraceId(right))
    return 200, diff_to_dict(result)


def list_snapshots(
    ctx: ApiContext, _params: dict[str, str], _query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for snapshot_id in ctx.snapshot_engine.list_ids():
        snap = ctx.snapshot_engine.get(snapshot_id)
        if snap is None:
            continue
        items.append(
            {
                "snapshot_id": str(snapshot_id),
                "scope": snap.scope,
                "scopes": [s.value for s in snap.populated_scopes],
            }
        )
    return 200, {"snapshots": items}


def get_snapshot(
    ctx: ApiContext, params: dict[str, str], _query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    snap = ctx.snapshot_engine.get(TraceId(params["id"]))
    if snap is None:
        return 404, {"error": f"snapshot not found: {params['id']}"}
    return 200, snapshot_to_dict(snap)


ROUTES: list[tuple[str, Handler]] = [
    ("/api/health", health),
    ("/api/traces", list_traces),
    ("/api/traces/{id}", get_trace),
    ("/api/traces/{id}/replay", get_replay),
    ("/api/traces/{id}/rca", get_rca),
    ("/api/diff", get_diff),
    ("/api/snapshots", list_snapshots),
    ("/api/snapshots/{id}", get_snapshot),
]
