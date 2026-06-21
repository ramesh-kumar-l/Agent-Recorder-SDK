"""ReplaySession <-> dict <-> JSON bytes conversion.

Mirrors the trace codec: ``replay_to_dict``/``replay_from_dict`` round-trip
exactly, and ``canonical_bytes`` (reused from json_codec) gives deterministic
bytes for the determinism harness. See project-memory-bank/07-replay-model.md.
"""

from __future__ import annotations

from typing import Any

from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.replay import (
    ReplayMode,
    ReplayResult,
    ReplaySession,
    ReplayStep,
)
from agent_recorder.domain.span import SpanKind
from agent_recorder.domain.value_objects import Status
from agent_recorder.serialization.timefmt import iso_to_ns, ns_to_iso

# ---------------------------------------------------------------- encode ----


def _step_to_dict(step: ReplayStep) -> dict[str, Any]:
    return {
        "index": step.index,
        "span_id": str(step.span_id),
        "kind": step.kind.value,
        "name": step.name,
        "status": step.status.value,
        "state_before": step.state_before,
        "state_after": step.state_after,
    }


def _result_to_dict(result: ReplayResult) -> dict[str, Any]:
    return {
        "status": result.status.value,
        "output": result.output,
        "total_steps": result.total_steps,
    }


def replay_to_dict(session: ReplaySession) -> dict[str, Any]:
    """Convert a ReplaySession to its wire-form dict."""
    return {
        "replay_id": str(session.replay_id),
        "source_trace_id": str(session.source_trace_id),
        "mode": session.mode.value,
        "created_at": ns_to_iso(session.created_at),
        "initial_state": session.initial_state,
        "steps": [_step_to_dict(s) for s in session.steps],
        "result": _result_to_dict(session.result),
    }


# ---------------------------------------------------------------- decode ----


def _step_from_dict(d: dict[str, Any]) -> ReplayStep:
    return ReplayStep(
        index=int(d["index"]),
        span_id=SpanId(d["span_id"]),
        kind=SpanKind(d["kind"]),
        name=d["name"],
        status=Status(d.get("status", "ok")),
        state_before=dict(d.get("state_before") or {}),
        state_after=dict(d.get("state_after") or {}),
    )


def _result_from_dict(d: dict[str, Any] | None) -> ReplayResult:
    if not d:
        return ReplayResult(status=Status.OK)
    return ReplayResult(
        status=Status(d.get("status", "ok")),
        output=dict(d.get("output") or {}),
        total_steps=int(d.get("total_steps", 0)),
    )


def replay_from_dict(d: dict[str, Any]) -> ReplaySession:
    """Reconstruct a ReplaySession from its wire-form dict."""
    return ReplaySession(
        replay_id=TraceId(d["replay_id"]),
        source_trace_id=TraceId(d["source_trace_id"]),
        mode=ReplayMode(d.get("mode", "reconstructive")),
        created_at=iso_to_ns(d["created_at"]),
        initial_state=dict(d.get("initial_state") or {}),
        steps=tuple(_step_from_dict(s) for s in d.get("steps") or ()),
        result=_result_from_dict(d.get("result")),
    )
