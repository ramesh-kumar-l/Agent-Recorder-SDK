"""TraceDiff <-> dict <-> JSON bytes conversion.

Mirrors the trace/replay codecs: ``diff_to_dict``/``diff_from_dict`` round-trip
exactly, and ``canonical_bytes`` (reused from json_codec) gives deterministic
bytes for the determinism harness. See project-memory-bank/08-diff-model.md.
"""

from __future__ import annotations

from typing import Any

from agent_recorder.domain.diff import (
    ChangeKind,
    DiffSummary,
    FieldDelta,
    OutcomeDelta,
    SpanDiff,
    TraceDiff,
)
from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import SpanKind
from agent_recorder.domain.value_objects import Status
from agent_recorder.serialization.timefmt import iso_to_ns, ns_to_iso

# ---------------------------------------------------------------- encode ----


def _field_delta_to_dict(d: FieldDelta) -> dict[str, Any]:
    return {"path": d.path, "left": d.left, "right": d.right}


def _span_diff_to_dict(d: SpanDiff) -> dict[str, Any]:
    return {
        "change": d.change.value,
        "kind": d.kind.value,
        "name": d.name,
        "left_span_id": None if d.left_span_id is None else str(d.left_span_id),
        "right_span_id": None if d.right_span_id is None else str(d.right_span_id),
        "field_deltas": [_field_delta_to_dict(f) for f in d.field_deltas],
    }


def _summary_to_dict(s: DiffSummary) -> dict[str, Any]:
    return {
        "unchanged": s.unchanged,
        "modified": s.modified,
        "added": s.added,
        "removed": s.removed,
        "moved": s.moved,
    }


def _outcome_to_dict(o: OutcomeDelta) -> dict[str, Any]:
    return {
        "left_status": o.left_status.value,
        "right_status": o.right_status.value,
        "token_delta": o.token_delta,
        "cost_delta": o.cost_delta,
        "duration_delta_ms": o.duration_delta_ms,
    }


def diff_to_dict(diff: TraceDiff) -> dict[str, Any]:
    """Convert a TraceDiff to its wire-form dict."""
    return {
        "diff_id": str(diff.diff_id),
        "left_trace_id": str(diff.left_trace_id),
        "right_trace_id": str(diff.right_trace_id),
        "created_at": ns_to_iso(diff.created_at),
        "summary": _summary_to_dict(diff.summary),
        "outcome_delta": _outcome_to_dict(diff.outcome_delta),
        "span_diffs": [_span_diff_to_dict(d) for d in diff.span_diffs],
    }


# ---------------------------------------------------------------- decode ----


def _field_delta_from_dict(d: dict[str, Any]) -> FieldDelta:
    return FieldDelta(path=d["path"], left=d.get("left"), right=d.get("right"))


def _span_diff_from_dict(d: dict[str, Any]) -> SpanDiff:
    left = d.get("left_span_id")
    right = d.get("right_span_id")
    return SpanDiff(
        change=ChangeKind(d["change"]),
        kind=SpanKind(d["kind"]),
        name=d["name"],
        left_span_id=None if left is None else SpanId(left),
        right_span_id=None if right is None else SpanId(right),
        field_deltas=tuple(
            _field_delta_from_dict(f) for f in d.get("field_deltas") or ()
        ),
    )


def _summary_from_dict(d: dict[str, Any] | None) -> DiffSummary:
    if not d:
        return DiffSummary()
    return DiffSummary(
        unchanged=int(d.get("unchanged", 0)),
        modified=int(d.get("modified", 0)),
        added=int(d.get("added", 0)),
        removed=int(d.get("removed", 0)),
        moved=int(d.get("moved", 0)),
    )


def _outcome_from_dict(d: dict[str, Any]) -> OutcomeDelta:
    return OutcomeDelta(
        left_status=Status(d.get("left_status", "ok")),
        right_status=Status(d.get("right_status", "ok")),
        token_delta=int(d.get("token_delta", 0)),
        cost_delta=float(d.get("cost_delta", 0.0)),
        duration_delta_ms=float(d.get("duration_delta_ms", 0.0)),
    )


def diff_from_dict(d: dict[str, Any]) -> TraceDiff:
    """Reconstruct a TraceDiff from its wire-form dict."""
    return TraceDiff(
        diff_id=TraceId(d["diff_id"]),
        left_trace_id=TraceId(d["left_trace_id"]),
        right_trace_id=TraceId(d["right_trace_id"]),
        created_at=iso_to_ns(d["created_at"]),
        summary=_summary_from_dict(d.get("summary")),
        outcome_delta=_outcome_from_dict(d["outcome_delta"]),
        span_diffs=tuple(_span_diff_from_dict(s) for s in d.get("span_diffs") or ()),
    )
