"""Capture-overhead gate: recording must add < 5% to an agent's runtime.

Rather than differencing two large noisy wall-clock timings (unstable on a busy
CI box), we measure the SDK's actual per-step hot-path cost directly in a tight
loop: the time to open and close one span. We then assert that cost is under 5%
of a deliberately *conservative* 1 ms reference step. Real agent steps (LLM,
tool, network calls) are typically tens of milliseconds or more, so the true
overhead is far below this bound. See project-memory-bank/16-performance-targets.md.
"""

from __future__ import annotations

import time

from agent_recorder.application.recorder import Recorder
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.trace import Trace
from agent_recorder.redaction.default_redactor import NoopRedactor
from agent_recorder.testing import FrozenClock, SequenceIdGen

# Conservative reference: even a 1 ms step keeps overhead < 5% at this bound.
REFERENCE_STEP_SECONDS = 1e-3
OVERHEAD_BUDGET = 0.05
PER_SPAN_BUDGET_SECONDS = REFERENCE_STEP_SECONDS * OVERHEAD_BUDGET  # 50 µs

_ITERATIONS = 20_000
_REPS = 7


class _NullStore:
    def put(self, trace: Trace) -> None: ...
    def get(self, trace_id: TraceId) -> Trace | None:
        return None
    def list_ids(self) -> list[TraceId]:
        return []
    def delete(self, trace_id: TraceId) -> bool:
        return False


def _recorder() -> Recorder:
    return Recorder(
        clock=FrozenClock(),
        id_gen=SequenceIdGen(time_ms=1),
        store=_NullStore(),
        redactor=NoopRedactor(),
    )


def _per_span_seconds() -> float:
    rec = _recorder()
    trace = rec.record("agent.run")
    for _ in range(200):  # warm up
        with trace.span("tool", name="s"):
            pass
    best = float("inf")
    for _ in range(_REPS):
        start = time.perf_counter()
        for _ in range(_ITERATIONS):
            with trace.span("tool", name="s"):
                pass
        best = min(best, (time.perf_counter() - start) / _ITERATIONS)
    return best


def test_per_span_overhead_under_budget() -> None:
    per_span = _per_span_seconds()
    overhead = per_span / REFERENCE_STEP_SECONDS
    assert per_span < PER_SPAN_BUDGET_SECONDS, (
        f"per-span cost {per_span * 1e6:.1f}us implies {overhead:.1%} overhead "
        f"on a {REFERENCE_STEP_SECONDS * 1e3:.0f}ms step (budget {OVERHEAD_BUDGET:.0%})"
    )
