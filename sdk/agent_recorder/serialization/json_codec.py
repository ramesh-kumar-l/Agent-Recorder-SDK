"""Trace <-> dict <-> JSON bytes conversion.

``trace_to_dict``/``trace_from_dict`` must round-trip exactly. ``canonical_bytes``
produces deterministic (sorted-key, compact) JSON suitable for content hashing
and diffing in later phases. See project-memory-bank/06-trace-model.md and
08-diff-model.md.
"""

from __future__ import annotations

import json
from typing import Any

from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import Event, Span, SpanKind
from agent_recorder.domain.trace import Totals, Trace
from agent_recorder.domain.value_objects import (
    Cost,
    ErrorInfo,
    Redaction,
    RedactionStrategy,
    Status,
    TokenUsage,
)
from agent_recorder.serialization.timefmt import iso_to_ns, ns_to_iso

# ---------------------------------------------------------------- encode ----


def _event_to_dict(ev: Event) -> dict[str, Any]:
    return {"ts": ns_to_iso(ev.ts), "name": ev.name, "data": ev.data}


def _error_to_dict(err: ErrorInfo) -> dict[str, Any]:
    return {"type": err.type, "message": err.message, "stack": err.stack}


def _span_to_dict(span: Span) -> dict[str, Any]:
    return {
        "span_id": str(span.span_id),
        "parent_span_id": (
            None if span.parent_span_id is None else str(span.parent_span_id)
        ),
        "kind": span.kind.value,
        "name": span.name,
        "started_at": ns_to_iso(span.started_at),
        "ended_at": None if span.ended_at is None else ns_to_iso(span.ended_at),
        "status": span.status.value,
        "attributes": span.attributes,
        "events": [_event_to_dict(e) for e in span.events],
        "error": None if span.error is None else _error_to_dict(span.error),
    }


def _totals_to_dict(totals: Totals) -> dict[str, Any]:
    return {
        "tokens": {
            "prompt": totals.tokens.prompt,
            "completion": totals.tokens.completion,
            "total": totals.tokens.total,
        },
        "cost": {
            "amount": totals.cost.amount,
            "currency": totals.cost.currency,
            "source": totals.cost.source,
        },
        "duration_ms": totals.duration_ms,
    }


def _redaction_to_dict(r: Redaction) -> dict[str, Any]:
    return {"field_path": r.field_path, "strategy": r.strategy.value, "reason": r.reason}


def trace_to_dict(trace: Trace) -> dict[str, Any]:
    """Convert a Trace to its wire-form dict."""
    return {
        "schema_version": trace.schema_version,
        "trace_id": str(trace.trace_id),
        "name": trace.name,
        "started_at": ns_to_iso(trace.started_at),
        "ended_at": None if trace.ended_at is None else ns_to_iso(trace.ended_at),
        "status": trace.status.value,
        "input": trace.input,
        "output": trace.output,
        "metadata": trace.metadata,
        "attributes": trace.attributes,
        "spans": [_span_to_dict(s) for s in trace.spans],
        "redactions": [_redaction_to_dict(r) for r in trace.redactions],
        "totals": _totals_to_dict(trace.totals),
    }


# ---------------------------------------------------------------- decode ----


def _event_from_dict(d: dict[str, Any]) -> Event:
    return Event(ts=iso_to_ns(d["ts"]), name=d["name"], data=dict(d.get("data") or {}))


def _error_from_dict(d: dict[str, Any] | None) -> ErrorInfo | None:
    if d is None:
        return None
    return ErrorInfo(type=d["type"], message=d["message"], stack=d.get("stack"))


def _span_from_dict(d: dict[str, Any]) -> Span:
    parent = d.get("parent_span_id")
    ended = d.get("ended_at")
    return Span(
        span_id=SpanId(d["span_id"]),
        kind=SpanKind(d["kind"]),
        name=d["name"],
        started_at=iso_to_ns(d["started_at"]),
        ended_at=None if ended is None else iso_to_ns(ended),
        parent_span_id=None if parent is None else SpanId(parent),
        status=Status(d.get("status", "ok")),
        attributes=dict(d.get("attributes") or {}),
        events=tuple(_event_from_dict(e) for e in d.get("events") or ()),
        error=_error_from_dict(d.get("error")),
    )


def _totals_from_dict(d: dict[str, Any] | None) -> Totals:
    if not d:
        return Totals()
    tok = d.get("tokens") or {}
    cost = d.get("cost") or {}
    return Totals(
        tokens=TokenUsage(
            prompt=int(tok.get("prompt", 0)),
            completion=int(tok.get("completion", 0)),
            total=int(tok.get("total", 0)),
        ),
        cost=Cost(
            amount=float(cost.get("amount", 0.0)),
            currency=cost.get("currency", "USD"),
            source=cost.get("source", "unknown"),
        ),
        duration_ms=float(d.get("duration_ms", 0.0)),
    )


def _redaction_from_dict(d: dict[str, Any]) -> Redaction:
    return Redaction(
        field_path=d["field_path"],
        strategy=RedactionStrategy(d["strategy"]),
        reason=d.get("reason", ""),
    )


def trace_from_dict(d: dict[str, Any]) -> Trace:
    """Reconstruct a Trace from its wire-form dict."""
    ended = d.get("ended_at")
    return Trace(
        trace_id=TraceId(d["trace_id"]),
        name=d["name"],
        started_at=iso_to_ns(d["started_at"]),
        ended_at=None if ended is None else iso_to_ns(ended),
        status=Status(d.get("status", "ok")),
        schema_version=d.get("schema_version", "1.0"),
        input=dict(d.get("input") or {}),
        output=dict(d.get("output") or {}),
        metadata=dict(d.get("metadata") or {}),
        attributes=dict(d.get("attributes") or {}),
        spans=tuple(_span_from_dict(s) for s in d.get("spans") or ()),
        redactions=tuple(_redaction_from_dict(r) for r in d.get("redactions") or ()),
        totals=_totals_from_dict(d.get("totals")),
    )


# ----------------------------------------------------------------- bytes ----


def canonical_bytes(payload: dict[str, Any]) -> bytes:
    """Deterministic, compact JSON bytes for hashing/diffing."""
    return json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")


def pretty_bytes(payload: dict[str, Any]) -> bytes:
    """Human-readable JSON bytes for file storage and the CLI."""
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
