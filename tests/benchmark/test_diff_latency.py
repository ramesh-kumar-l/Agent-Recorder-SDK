"""Diff-latency gate: diffing two typical traces < 500 ms.

Diffing is pure Python over the in-memory span lists (alignment + per-span
field comparison), so it is far under budget; we assert against a conservative
reference pair of 50 spans each, with a handful of modified spans, best of
several reps to stay stable on a busy CI box.
See project-memory-bank/16-performance-targets.md and 08-diff-model.md.
"""

from __future__ import annotations

import time

from agent_recorder.application.diff.engine import DiffEngine
from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.trace import Trace
from agent_recorder.testing import FrozenClock, SequenceIdGen

DIFF_BUDGET_SECONDS = 0.500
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


def _reference_trace(trace_id: str, bump: int) -> Trace:
    kinds = list(SpanKind)
    spans = tuple(
        Span(
            span_id=SpanId(f"{trace_id}-S{i:04d}"),
            kind=kinds[i % len(kinds)],
            name=f"span-{i}",
            started_at=i * 1000,
            ended_at=i * 1000 + 500,
            # every 10th span differs between the two traces
            attributes={"temperature": 0.2 + (bump if i % 10 == 0 else 0)},
        )
        for i in range(_SPAN_COUNT)
    )
    return Trace(
        trace_id=TraceId(trace_id),
        name="agent.run",
        started_at=0,
        ended_at=_SPAN_COUNT * 1000,
        spans=spans,
    )


def _engine() -> DiffEngine:
    return DiffEngine(
        clock=FrozenClock(), id_gen=SequenceIdGen(time_ms=1), store=_NullStore()
    )


def test_diff_latency_under_budget() -> None:
    engine = _engine()
    left = _reference_trace("L", 0)
    right = _reference_trace("R", 0.5)
    engine.diff_traces(left, right)  # warm up
    best = float("inf")
    for _ in range(_REPS):
        start = time.perf_counter()
        diff = engine.diff_traces(left, right)
        best = min(best, time.perf_counter() - start)
    assert diff.summary.modified == 5
    assert best < DIFF_BUDGET_SECONDS, (
        f"diff took {best * 1e3:.1f}ms for {_SPAN_COUNT} spans "
        f"(budget {DIFF_BUDGET_SECONDS * 1e3:.0f}ms)"
    )
