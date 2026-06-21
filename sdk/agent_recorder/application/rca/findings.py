"""Anomaly & failure heuristics for RCA.

A small library of pure, deterministic rules that inspect a trace's spans (in
timeline order) and surface findings — contributing factors and anomalies — plus
the selection of the single most likely root cause. Each rule is independent:
adding one never changes the others; the engine simply collects their output and
keeps them in timeline order. No thresholds are invented — rules fire only on
unambiguous signals (errors, timeouts, cancellations, empty retrievals,
recovered errors, missing output). See project-memory-bank/05-domain-model.md.
"""

from __future__ import annotations

from agent_recorder.domain.rca import Finding, RootCause, Severity
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.trace import Trace
from agent_recorder.domain.value_objects import Status

_FAILED = frozenset({Status.ERROR, Status.TIMEOUT, Status.CANCELLED})
_RESULT_LIST_KEYS = ("results", "documents", "hits", "matches", "chunks")


def _failed(span: Span) -> bool:
    return span.status in _FAILED or span.error is not None


def collect_findings(ordered: list[Span]) -> list[Finding]:
    """Span-level findings across the timeline, in execution order."""
    findings: list[Finding] = []
    for span in ordered:
        findings.extend(_span_findings(span))
    return findings


def _span_findings(span: Span) -> list[Finding]:
    out: list[Finding] = []
    if span.status is Status.ERROR or span.error is not None:
        out.append(_error_finding(span))
    elif span.status is Status.TIMEOUT:
        out.append(
            Finding(
                code="timeout",
                severity=Severity.ERROR,
                summary=f"{span.kind.value} '{span.name}' timed out",
                span_id=span.span_id,
            )
        )
    elif span.status is Status.CANCELLED:
        out.append(
            Finding(
                code="cancelled",
                severity=Severity.WARNING,
                summary=f"{span.kind.value} '{span.name}' was cancelled",
                span_id=span.span_id,
            )
        )
    if _is_empty_retrieval(span):
        out.append(
            Finding(
                code="empty_retrieval",
                severity=Severity.WARNING,
                summary=f"retrieval '{span.name}' returned no results",
                span_id=span.span_id,
                detail={"result_count": 0},
            )
        )
    return out


def _error_finding(span: Span) -> Finding:
    etype = span.error.type if span.error else "error"
    message = span.error.message if span.error else ""
    severity = Severity.CRITICAL if span.kind is SpanKind.AGENT else Severity.ERROR
    detail: dict[str, str] = {"error_type": etype}
    if message:
        detail["error_message"] = message
    return Finding(
        code="span_error",
        severity=severity,
        summary=f"{span.kind.value} '{span.name}' failed: {etype}",
        span_id=span.span_id,
        detail=detail,
    )


def _is_empty_retrieval(span: Span) -> bool:
    if span.kind is not SpanKind.RETRIEVAL or _failed(span):
        return False
    attrs = span.attributes
    if "result_count" in attrs:
        return _as_int(attrs["result_count"]) == 0
    for key in _RESULT_LIST_KEYS:
        value = attrs.get(key)
        if isinstance(value, (list, tuple)):
            return len(value) == 0
    return False


def _as_int(value: object) -> int:
    if isinstance(value, bool):
        return -1
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return -1
    return -1


def trace_findings(trace: Trace) -> list[Finding]:
    """Trace-level findings that need the whole trace, not a single span."""
    out: list[Finding] = []
    failures = [s for s in trace.spans if _failed(s)]
    if trace.status is Status.OK and failures:
        out.append(
            Finding(
                code="recovered_errors",
                severity=Severity.INFO,
                summary=(
                    f"trace succeeded despite {len(failures)} failing span(s)"
                ),
                detail={"failed_spans": len(failures)},
            )
        )
    if trace.status is Status.OK and not trace.output:
        out.append(
            Finding(
                code="no_output",
                severity=Severity.INFO,
                summary="trace completed successfully but produced no output",
            )
        )
    return out


def select_root_cause(ordered: list[Span]) -> RootCause | None:
    """The earliest failing span in the timeline is the root-cause candidate."""
    for span in ordered:
        if _failed(span):
            detail = span.error.type if span.error else span.status.value
            return RootCause(
                span_id=span.span_id,
                kind=span.kind,
                name=span.name,
                summary=f"{span.kind.value} '{span.name}' ({detail})",
            )
    return None
