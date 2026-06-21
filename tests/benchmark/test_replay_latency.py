"""Replay-latency gate: reconstructive replay of a typical trace < 200 ms.

Reconstructive replay is pure Python over the in-memory span list, so it is far
under budget; we assert against a conservative reference trace of 50 spans (best
of several reps to stay stable on a busy CI box).
See project-memory-bank/16-performance-targets.md and 07-replay-model.md.
"""

from __future__ import annotations

import time

from agent_recorder.application.replay.engine import ReplayEngine
from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.trace import Trace
from agent_recorder.testing import FrozenClock, SequenceIdGen

REPLAY_BUDGET_SECONDS = 0.200
_SPAN_COUNT = 50
_REPS = 5


class _NullStore:
    def put(self, trace: Trace) -> None: ...
    def get(self, trace_id: TraceId) -> Trace | None:
        return None
    def list_ids(self) -> list[TraceId]:
        return []
    def delete(self, trace_id: TraceId) -> bool:
        return False


def _reference_trace() -> Trace:
    kinds = list(SpanKind)
    spans = tuple(
        Span(
            span_id=SpanId(f"S{i:04d}"),
            kind=kinds[i % len(kinds)],
            name=f"span-{i}",
            started_at=i * 1000,
            ended_at=i * 1000 + 500,
            attributes={"token_usage": {"prompt": 10, "completion": 5}},
        )
        for i in range(_SPAN_COUNT)
    )
    return Trace(
        trace_id=TraceId("T-PERF"),
        name="agent.run",
        started_at=0,
        ended_at=_SPAN_COUNT * 1000,
        spans=spans,
    )


def _engine() -> ReplayEngine:
    return ReplayEngine(
        clock=FrozenClock(), id_gen=SequenceIdGen(time_ms=1), store=_NullStore()
    )


def test_replay_latency_under_budget() -> None:
    engine = _engine()
    trace = _reference_trace()
    engine.replay_trace(trace)  # warm up
    best = float("inf")
    for _ in range(_REPS):
        start = time.perf_counter()
        session = engine.replay_trace(trace)
        best = min(best, time.perf_counter() - start)
    assert session.step_count == _SPAN_COUNT
    assert best < REPLAY_BUDGET_SECONDS, (
        f"replay took {best * 1e3:.1f}ms for {_SPAN_COUNT} spans "
        f"(budget {REPLAY_BUDGET_SECONDS * 1e3:.0f}ms)"
    )
