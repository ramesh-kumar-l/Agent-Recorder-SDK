"""Determinism harness: a diff is byte-stable and reflexively clean.

A diff reads only the two immutable traces and injected ports, so two diffs of
the same pair with freshly-seeded frozen Clock/IdGen must serialize to identical
canonical bytes. Diffing a trace against itself must report no changes.
See project-memory-bank/08-diff-model.md.
"""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from agent_recorder.application.diff.engine import DiffEngine
from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.trace import Trace
from agent_recorder.serialization.diff_codec import diff_to_dict
from agent_recorder.serialization.json_codec import canonical_bytes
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


def _fresh_engine() -> DiffEngine:
    return DiffEngine(
        clock=FrozenClock(start_ns=9_000),
        id_gen=SequenceIdGen(time_ms=7),
        store=_NullStore(),
    )


@st.composite
def _traces(draw: st.DrawFn, trace_id: str) -> Trace:
    n = draw(st.integers(min_value=0, max_value=10))
    spans = tuple(
        Span(
            span_id=SpanId(f"{trace_id}-S{i:04d}"),
            kind=draw(st.sampled_from(_KINDS)),
            name=f"span-{i}",
            started_at=draw(st.integers(min_value=0, max_value=10_000)),
            ended_at=20_000 + i,
            attributes={"temperature": draw(st.integers(0, 9))},
        )
        for i in range(n)
    )
    return Trace(
        trace_id=TraceId(trace_id),
        name="agent.run",
        started_at=0,
        ended_at=30_000,
        spans=spans,
    )


@given(_traces("L"), _traces("R"))
def test_diff_is_byte_stable(left: Trace, right: Trace) -> None:
    first = canonical_bytes(diff_to_dict(_fresh_engine().diff_traces(left, right)))
    second = canonical_bytes(diff_to_dict(_fresh_engine().diff_traces(left, right)))
    assert first == second


@given(_traces("X"))
def test_diff_against_self_is_clean(trace: Trace) -> None:
    diff = _fresh_engine().diff_traces(trace, trace)
    assert diff.is_clean
    assert diff.summary.unchanged == len(trace.spans)
