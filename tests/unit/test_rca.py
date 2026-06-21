"""Unit tests for the RCA engine: outcome, decision path, root cause, findings."""

from __future__ import annotations

import pytest

from agent_recorder.application.rca.engine import RcaEngine
from agent_recorder.application.replay.engine import ReplayEngine
from agent_recorder.domain.errors import RcaError
from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.rca import RcaReport, Severity
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.trace import Trace
from agent_recorder.domain.value_objects import ErrorInfo, Status
from agent_recorder.serialization.rca_codec import rca_from_dict, rca_to_dict
from agent_recorder.testing import FrozenClock, SequenceIdGen


class _NullStore:
    def put(self, trace: Trace) -> None: ...
    def get(self, trace_id: TraceId) -> Trace | None:
        return None
    def list_ids(self) -> list[TraceId]:
        return []
    def delete(self, trace_id: TraceId) -> bool:
        return False


def _replay() -> ReplayEngine:
    return ReplayEngine(
        clock=FrozenClock(start_ns=1_000),
        id_gen=SequenceIdGen(time_ms=2),
        store=_NullStore(),
    )


def _engine() -> RcaEngine:
    return RcaEngine(
        clock=FrozenClock(start_ns=9_000),
        id_gen=SequenceIdGen(time_ms=5),
        store=_NullStore(),
        replay_engine=_replay(),
    )


def _span(
    span_id: str,
    kind: SpanKind,
    started: int,
    *,
    status: Status = Status.OK,
    error: ErrorInfo | None = None,
    **attrs: object,
) -> Span:
    return Span(
        span_id=SpanId(span_id),
        kind=kind,
        name=f"{kind.value}-{span_id}",
        started_at=started,
        ended_at=started + 1000,
        status=status,
        error=error,
        attributes=dict(attrs),
    )


def _trace(*spans: Span, status: Status = Status.OK, output: dict | None = None) -> Trace:
    return Trace(
        trace_id=TraceId("T1"),
        name="agent.run",
        started_at=50,
        ended_at=5000,
        status=status,
        output=output if output is not None else {"answer": "ok"},
        spans=spans,
    )


def test_clean_trace_has_no_root_cause_and_succeeds() -> None:
    report = _engine().analyze_trace(
        _trace(
            _span("A", SpanKind.LLM, 100, token_usage={"prompt": 5, "completion": 3}),
            _span("B", SpanKind.TOOL, 200),
        )
    )
    assert report.succeeded
    assert report.root_cause is None
    assert not report.has_findings
    assert "completed successfully" in report.summary


def test_decision_path_is_timeline_ordered() -> None:
    report = _engine().analyze_trace(
        _trace(
            _span("B", SpanKind.TOOL, started=200),
            _span("A", SpanKind.LLM, started=100),
            _span("C", SpanKind.DECISION, started=300),
        )
    )
    assert [s.index for s in report.decision_path] == [0, 1, 2]
    assert [str(s.span_id) for s in report.decision_path] == ["A", "B", "C"]


def test_failing_span_becomes_root_cause_and_finding() -> None:
    report = _engine().analyze_trace(
        _trace(
            _span("A", SpanKind.LLM, 100),
            _span(
                "B",
                SpanKind.TOOL,
                200,
                status=Status.ERROR,
                error=ErrorInfo(type="HTTPError", message="503"),
            ),
            status=Status.ERROR,
        )
    )
    assert report.failed
    assert report.root_cause is not None
    assert str(report.root_cause.span_id) == "B"
    assert "HTTPError" in report.root_cause.summary
    errors = report.findings_by_severity(Severity.ERROR)
    assert any(f.code == "span_error" for f in errors)
    assert report.findings[0].detail["error_type"] == "HTTPError"


def test_root_cause_is_earliest_failure() -> None:
    report = _engine().analyze_trace(
        _trace(
            _span("A", SpanKind.TOOL, 100, status=Status.ERROR,
                  error=ErrorInfo(type="First", message="x")),
            _span("B", SpanKind.TOOL, 200, status=Status.ERROR,
                  error=ErrorInfo(type="Second", message="y")),
            status=Status.ERROR,
        )
    )
    assert report.root_cause is not None
    assert str(report.root_cause.span_id) == "A"
    # The pinpointed failure on the path is the earliest one.
    flagged = [s for s in report.decision_path if s.is_failure]
    assert [str(s.span_id) for s in flagged] == ["A"]


def test_timeout_and_cancelled_produce_findings() -> None:
    report = _engine().analyze_trace(
        _trace(
            _span("A", SpanKind.TOOL, 100, status=Status.TIMEOUT),
            _span("B", SpanKind.LLM, 200, status=Status.CANCELLED),
            status=Status.TIMEOUT,
        )
    )
    codes = {f.code for f in report.findings}
    assert {"timeout", "cancelled"} <= codes


def test_empty_retrieval_is_flagged_as_anomaly() -> None:
    report = _engine().analyze_trace(
        _trace(
            _span("A", SpanKind.RETRIEVAL, 100, result_count=0),
            _span("B", SpanKind.RETRIEVAL, 200, results=["doc"]),
        )
    )
    empty = [f for f in report.findings if f.code == "empty_retrieval"]
    assert len(empty) == 1
    assert str(empty[0].span_id) == "A"


def test_recovered_errors_and_no_output_are_info_findings() -> None:
    report = _engine().analyze_trace(
        _trace(
            _span("A", SpanKind.TOOL, 100, status=Status.ERROR,
                  error=ErrorInfo(type="Flaky", message="retry")),
            status=Status.OK,
            output={},
        )
    )
    codes = {f.code for f in report.findings}
    assert "recovered_errors" in codes
    assert "no_output" in codes
    assert report.succeeded  # trace recovered


def test_agent_span_error_is_critical() -> None:
    report = _engine().analyze_trace(
        _trace(
            _span("A", SpanKind.AGENT, 100, status=Status.ERROR,
                  error=ErrorInfo(type="Fatal", message="boom")),
            status=Status.ERROR,
        )
    )
    assert report.findings_by_severity(Severity.CRITICAL)


def test_analyze_missing_trace_raises() -> None:
    with pytest.raises(RcaError, match="trace not found"):
        _engine().analyze(TraceId("MISSING"))


def test_analyze_does_not_mutate_source_trace() -> None:
    trace = _trace(
        _span("A", SpanKind.TOOL, 100, status=Status.ERROR,
              error=ErrorInfo(type="E", message="m")),
        status=Status.ERROR,
    )
    before = _trace_snapshot(trace)
    _engine().analyze_trace(trace)
    assert _trace_snapshot(trace) == before


def _trace_snapshot(trace: Trace) -> tuple[object, ...]:
    return tuple(
        (str(s.span_id), s.kind, s.status, dict(s.attributes)) for s in trace.spans
    )


def test_codec_round_trips_exactly() -> None:
    report = _engine().analyze_trace(
        _trace(
            _span("A", SpanKind.RETRIEVAL, 100, result_count=0),
            _span("B", SpanKind.TOOL, 200, status=Status.ERROR,
                  error=ErrorInfo(type="X", message="y")),
            status=Status.ERROR,
        )
    )
    restored = rca_from_dict(rca_to_dict(report))
    assert isinstance(restored, RcaReport)
    assert rca_to_dict(restored) == rca_to_dict(report)
    assert restored == report
