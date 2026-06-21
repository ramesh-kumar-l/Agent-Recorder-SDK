"""Determinism harness: replay is byte-stable given the same trace and ports.

A replay reads only the immutable trace and injected ports, so two replays of
the same trace with freshly-seeded frozen Clock/IdGen must serialize to
identical canonical bytes. See project-memory-bank/07-replay-model.md.
"""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from agent_recorder.application.replay.engine import ReplayEngine
from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.trace import Trace
from agent_recorder.serialization.json_codec import canonical_bytes
from agent_recorder.serialization.replay_codec import replay_to_dict
from agent_recorder.testing import FrozenClock, SequenceIdGen

_KINDS = list(SpanKind)


class _NullStore:
    def put(self, trace: Trace) -> None: ...
    def get(self, trace_id: TraceId) -> Trace | None:
        return None
    def list_ids(self) -> list[TraceId]:
        return []
    def delete(self, trace_id: TraceId) -> bool:
        return False


def _fresh_engine() -> ReplayEngine:
    return ReplayEngine(
        clock=FrozenClock(start_ns=9_000),
        id_gen=SequenceIdGen(time_ms=7),
        store=_NullStore(),
    )


@st.composite
def _traces(draw: st.DrawFn) -> Trace:
    n = draw(st.integers(min_value=0, max_value=12))
    spans = tuple(
        Span(
            span_id=SpanId(f"S{i:04d}"),
            kind=draw(st.sampled_from(_KINDS)),
            name=f"span-{i}",
            started_at=draw(st.integers(min_value=0, max_value=10_000)),
            ended_at=20_000 + i,
            attributes={"token_usage": {"prompt": draw(st.integers(0, 50))}},
        )
        for i in range(n)
    )
    return Trace(
        trace_id=TraceId("T-DET"),
        name="agent.run",
        started_at=0,
        ended_at=30_000,
        spans=spans,
    )


@given(_traces())
def test_replay_is_byte_stable(trace: Trace) -> None:
    first = canonical_bytes(replay_to_dict(_fresh_engine().replay_trace(trace)))
    second = canonical_bytes(replay_to_dict(_fresh_engine().replay_trace(trace)))
    assert first == second


@given(_traces())
def test_step_count_equals_span_count(trace: Trace) -> None:
    session = _fresh_engine().replay_trace(trace)
    assert session.step_count == len(trace.spans)
