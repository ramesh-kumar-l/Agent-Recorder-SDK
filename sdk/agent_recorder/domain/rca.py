"""The RcaReport aggregate: an explanation of why a trace ended as it did.

Root Cause Analysis is the explainability layer. Given a recorded ``Trace`` it
produces a pure, immutable ``RcaReport`` — the trace outcome, the most likely
root cause of a failure, the decision path the agent took, and a list of
findings (contributing factors / anomalies). The report is reconstructed
deterministically from the immutable trace (replay-assisted), so analysing the
same trace with the same injected ports yields a byte-identical report. See
project-memory-bank/05-domain-model.md (RCA) and 07-replay-model.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import SpanKind
from agent_recorder.domain.value_objects import Status


class Severity(str, Enum):
    """How serious a finding is, in ascending order."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass(frozen=True, slots=True)
class Finding:
    """One observation about the trace: a contributing factor or anomaly.

    ``code`` is a stable machine-readable label (e.g. ``span_error``); ``detail``
    carries structured context. ``span_id`` is ``None`` for trace-level findings.
    """

    code: str
    severity: Severity
    summary: str
    span_id: SpanId | None = None
    detail: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class DecisionStep:
    """One step on the agent's decision path (a span in timeline order)."""

    index: int
    span_id: SpanId
    kind: SpanKind
    name: str
    status: Status
    is_failure: bool = False


@dataclass(frozen=True, slots=True)
class RootCause:
    """The most likely cause of a failed trace (the earliest failing span)."""

    span_id: SpanId
    kind: SpanKind
    name: str
    summary: str


@dataclass(frozen=True, slots=True)
class RcaReport:
    """An immutable, deterministic explanation of a trace's outcome."""

    rca_id: TraceId
    trace_id: TraceId
    created_at: int  # epoch nanoseconds, UTC
    status: Status
    summary: str
    root_cause: RootCause | None = None
    decision_path: tuple[DecisionStep, ...] = ()
    findings: tuple[Finding, ...] = ()

    @property
    def succeeded(self) -> bool:
        return self.status is Status.OK

    @property
    def failed(self) -> bool:
        return not self.succeeded

    @property
    def has_findings(self) -> bool:
        return bool(self.findings)

    def findings_by_severity(self, severity: Severity) -> tuple[Finding, ...]:
        """Findings at exactly ``severity`` (in their original order)."""
        return tuple(f for f in self.findings if f.severity is severity)
