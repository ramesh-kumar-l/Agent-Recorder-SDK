"""Determinism harness: an RCA report is byte-stable and round-trips exactly.

A report is derived purely from the immutable trace plus injected ports, so two
analyses of the same trace with freshly-seeded frozen Clock/IdGen must serialize
to identical canonical bytes. See project-memory-bank/05-domain-model.md.
"""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from agent_recorder.application.rca.engine import RcaEngine
from agent_recorder.application.replay.engine import ReplayEngine
from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.trace import Trace
from agent_recorder.domain.value_objects import ErrorInfo, Status
from agent_recorder.serialization.json_codec import canonical_bytes
from agent_recorder.serialization.rca_codec import rca_from_dict, rca_to_dict
from agent_recorder.testing import FrozenClock, SequenceIdGen

_KINDS = list(SpanKind)
_STATUSES = list(Status)


class _NullStore:
    def put(self, trace: Trace) -> None: ...
    def get(self, trace_id: TraceId) -> Trace | None:
        return None
    def list_ids(self) -> list[TraceId]:
        return []
    def delete(self, trace_id: TraceId) -> bool:
        return False


def _fresh_engine() -> RcaEngine:
    return RcaEngine(
        clock=FrozenClock(start_ns=9_000),
        id_gen=SequenceIdGen(time_ms=5),
        store=_NullStore(),
        replay_engine=ReplayEngine(
            clock=FrozenClock(start_ns=1_000),
            id_gen=SequenceIdGen(time_ms=2),
            store=_NullStore(),
        ),
    )


@st.composite
def _trace(draw: st.DrawFn) -> Trace:
    count = draw(st.integers(min_value=0, max_value=6))
    spans: list[Span] = []
    for i in range(count):
        status = draw(st.sampled_from(_STATUSES))
        has_error = status is Status.ERROR or draw(st.booleans())
        spans.append(
            Span(
                span_id=SpanId(f"S{i:02d}"),
                kind=draw(st.sampled_from(_KINDS)),
                name=f"span-{i}",
                started_at=100 + i * 10,
                ended_at=105 + i * 10,
                status=status,
                error=(
                    ErrorInfo(type="E", message="m")
                    if has_error and status is Status.ERROR
                    else None
                ),
                attributes={"result_count": draw(st.integers(0, 3))},
            )
        )
    trace_status = draw(st.sampled_from(_STATUSES))
    return Trace(
        trace_id=TraceId("T1"),
        name="agent.run",
        started_at=50,
        ended_at=400,
        status=trace_status,
        output=draw(st.sampled_from([{}, {"answer": "ok"}])),
        spans=tuple(spans),
    )


@given(_trace())
def test_report_is_byte_stable(trace: Trace) -> None:
    first = canonical_bytes(rca_to_dict(_fresh_engine().analyze_trace(trace)))
    second = canonical_bytes(rca_to_dict(_fresh_engine().analyze_trace(trace)))
    assert first == second


@given(_trace())
def test_report_round_trips(trace: Trace) -> None:
    report = _fresh_engine().analyze_trace(trace)
    assert rca_from_dict(rca_to_dict(report)) == report
