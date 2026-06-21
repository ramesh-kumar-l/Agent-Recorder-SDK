"""RcaEngine: the Root Cause Analysis use case.

Loads a stored ``Trace``, reconstructs it through the ``ReplayEngine``
(replay-assisted debugging), and produces an immutable ``RcaReport``: the
outcome, the decision path the agent took, the most likely root cause of any
failure, and a list of findings. Analysis is pure and offline and never mutates
the source trace. Determinism comes from injected ports — a frozen Clock/IdGen
yields a byte-identical report. RCA is an explicit analysis operation (not on the
capture hot path) so it surfaces failures as typed ``RcaError``s. See
project-memory-bank/05-domain-model.md and 07-replay-model.md.
"""

from __future__ import annotations

from agent_recorder.application.rca.findings import (
    collect_findings,
    select_root_cause,
    trace_findings,
)
from agent_recorder.application.replay.engine import ReplayEngine
from agent_recorder.domain.errors import RcaError
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.rca import (
    DecisionStep,
    Finding,
    RcaReport,
    RootCause,
)
from agent_recorder.domain.replay import ReplaySession
from agent_recorder.domain.span import Span
from agent_recorder.domain.trace import Trace
from agent_recorder.domain.value_objects import Status
from agent_recorder.ports.clock import Clock
from agent_recorder.ports.id_gen import IdGen
from agent_recorder.ports.store import TraceStore


class RcaEngine:
    """Produces RcaReports from stored traces (replay-assisted)."""

    def __init__(
        self,
        *,
        clock: Clock,
        id_gen: IdGen,
        store: TraceStore,
        replay_engine: ReplayEngine,
    ) -> None:
        self._clock = clock
        self._id_gen = id_gen
        self._store = store
        self._replay = replay_engine

    def analyze(self, trace_id: TraceId) -> RcaReport:
        """Analyse a stored trace by id. Raises RcaError if it is missing."""
        trace = self._store.get(trace_id)
        if trace is None:
            raise RcaError(f"trace not found: {trace_id}")
        return self.analyze_trace(trace)

    def analyze_trace(self, trace: Trace) -> RcaReport:
        """Analyse an in-memory trace (does not touch the store)."""
        session = self._replay.replay_trace(trace)
        ordered = _ordered_spans(trace, session)
        root_cause = select_root_cause(ordered)
        findings = tuple(collect_findings(ordered)) + tuple(trace_findings(trace))
        return RcaReport(
            rca_id=self._id_gen.new_trace_id(),
            trace_id=trace.trace_id,
            created_at=self._clock.now_ns(),
            status=trace.status,
            summary=_summary(trace, root_cause, findings),
            root_cause=root_cause,
            decision_path=_decision_path(ordered, root_cause),
            findings=findings,
        )


def _ordered_spans(trace: Trace, session: ReplaySession) -> list[Span]:
    """The trace's spans in replay (timeline) order."""
    spans: list[Span] = []
    for step in session.steps:
        span = trace.find_span(step.span_id)
        if span is not None:
            spans.append(span)
    return spans


def _decision_path(
    ordered: list[Span], root_cause: RootCause | None
) -> tuple[DecisionStep, ...]:
    failure_id = root_cause.span_id if root_cause is not None else None
    return tuple(
        DecisionStep(
            index=i,
            span_id=span.span_id,
            kind=span.kind,
            name=span.name,
            status=span.status,
            is_failure=span.span_id == failure_id,
        )
        for i, span in enumerate(ordered)
    )


def _summary(
    trace: Trace, root_cause: RootCause | None, findings: tuple[Finding, ...]
) -> str:
    if trace.status is Status.OK:
        if findings:
            return (
                f"Trace '{trace.name}' completed successfully "
                f"with {len(findings)} finding(s)."
            )
        return f"Trace '{trace.name}' completed successfully; no anomalies detected."
    base = f"Trace '{trace.name}' ended with status '{trace.status.value}'"
    if root_cause is not None:
        return f"{base}; likely root cause: {root_cause.summary}."
    return f"{base}; no failing span identified."
