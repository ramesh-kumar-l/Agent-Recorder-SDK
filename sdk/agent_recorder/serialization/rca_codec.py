"""RcaReport <-> dict <-> JSON bytes conversion.

Mirrors the trace/replay/diff/snapshot codecs: ``rca_to_dict``/``rca_from_dict``
round-trip exactly, and ``canonical_bytes`` (reused from json_codec) gives
deterministic bytes for the determinism harness. ``created_at`` serializes via
RFC3339. See project-memory-bank/05-domain-model.md.
"""

from __future__ import annotations

from typing import Any

from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.rca import (
    DecisionStep,
    Finding,
    RcaReport,
    RootCause,
    Severity,
)
from agent_recorder.domain.span import SpanKind
from agent_recorder.domain.value_objects import Status
from agent_recorder.serialization.timefmt import iso_to_ns, ns_to_iso

# ---------------------------------------------------------------- encode ----


def _finding_to_dict(f: Finding) -> dict[str, Any]:
    return {
        "code": f.code,
        "severity": f.severity.value,
        "summary": f.summary,
        "span_id": None if f.span_id is None else str(f.span_id),
        "detail": f.detail,
    }


def _step_to_dict(s: DecisionStep) -> dict[str, Any]:
    return {
        "index": s.index,
        "span_id": str(s.span_id),
        "kind": s.kind.value,
        "name": s.name,
        "status": s.status.value,
        "is_failure": s.is_failure,
    }


def _root_cause_to_dict(rc: RootCause | None) -> dict[str, Any] | None:
    if rc is None:
        return None
    return {
        "span_id": str(rc.span_id),
        "kind": rc.kind.value,
        "name": rc.name,
        "summary": rc.summary,
    }


def rca_to_dict(report: RcaReport) -> dict[str, Any]:
    """Convert an RcaReport to its wire-form dict."""
    return {
        "rca_id": str(report.rca_id),
        "trace_id": str(report.trace_id),
        "created_at": ns_to_iso(report.created_at),
        "status": report.status.value,
        "summary": report.summary,
        "root_cause": _root_cause_to_dict(report.root_cause),
        "decision_path": [_step_to_dict(s) for s in report.decision_path],
        "findings": [_finding_to_dict(f) for f in report.findings],
    }


# ---------------------------------------------------------------- decode ----


def _finding_from_dict(d: dict[str, Any]) -> Finding:
    span_id = d.get("span_id")
    return Finding(
        code=d["code"],
        severity=Severity(d["severity"]),
        summary=d["summary"],
        span_id=None if span_id is None else SpanId(span_id),
        detail=dict(d.get("detail") or {}),
    )


def _step_from_dict(d: dict[str, Any]) -> DecisionStep:
    return DecisionStep(
        index=int(d["index"]),
        span_id=SpanId(d["span_id"]),
        kind=SpanKind(d["kind"]),
        name=d["name"],
        status=Status(d.get("status", "ok")),
        is_failure=bool(d.get("is_failure", False)),
    )


def _root_cause_from_dict(d: dict[str, Any] | None) -> RootCause | None:
    if not d:
        return None
    return RootCause(
        span_id=SpanId(d["span_id"]),
        kind=SpanKind(d["kind"]),
        name=d["name"],
        summary=d["summary"],
    )


def rca_from_dict(d: dict[str, Any]) -> RcaReport:
    """Reconstruct an RcaReport from its wire-form dict."""
    return RcaReport(
        rca_id=TraceId(d["rca_id"]),
        trace_id=TraceId(d["trace_id"]),
        created_at=iso_to_ns(d["created_at"]),
        status=Status(d.get("status", "ok")),
        summary=d.get("summary", ""),
        root_cause=_root_cause_from_dict(d.get("root_cause")),
        decision_path=tuple(
            _step_from_dict(s) for s in d.get("decision_path") or ()
        ),
        findings=tuple(_finding_from_dict(f) for f in d.get("findings") or ()),
    )
