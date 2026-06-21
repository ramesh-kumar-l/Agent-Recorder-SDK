"""ReplayEngine: the Replay use case.

Loads a stored ``Trace`` and reconstructs an immutable ``ReplaySession`` from
it. Reconstructive replay is pure and offline; it never mutates the source
trace. Determinism comes from injected ports — with a frozen ``Clock``/``IdGen``
the same trace always yields a byte-identical session (the determinism harness).
See project-memory-bank/07-replay-model.md and 13-api-contracts.md.
"""

from __future__ import annotations

from agent_recorder.application.replay.reducer import build_steps, initial_state
from agent_recorder.application.replay.timeline import order_spans
from agent_recorder.domain.errors import ReplayError
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.replay import (
    ReplayMode,
    ReplayResult,
    ReplaySession,
)
from agent_recorder.domain.trace import Trace
from agent_recorder.ports.clock import Clock
from agent_recorder.ports.id_gen import IdGen
from agent_recorder.ports.store import TraceStore


class ReplayEngine:
    """Reconstructs ReplaySessions from stored traces."""

    def __init__(self, *, clock: Clock, id_gen: IdGen, store: TraceStore) -> None:
        self._clock = clock
        self._id_gen = id_gen
        self._store = store

    def replay(
        self,
        trace_id: TraceId,
        mode: ReplayMode = ReplayMode.RECONSTRUCTIVE,
    ) -> ReplaySession:
        """Replay a stored trace by id. Raises ReplayError if it is missing."""
        trace = self._store.get(trace_id)
        if trace is None:
            raise ReplayError(f"trace not found: {trace_id}")
        return self.replay_trace(trace, mode)

    def replay_trace(
        self,
        trace: Trace,
        mode: ReplayMode = ReplayMode.RECONSTRUCTIVE,
    ) -> ReplaySession:
        """Replay an in-memory trace (does not touch the store)."""
        if mode is ReplayMode.LIVE:
            raise ReplayError(
                "live re-execution is not available yet; it requires the "
                "original agent code and vendor-mock ports. Use "
                "ReplayMode.RECONSTRUCTIVE."
            )
        steps = build_steps(order_spans(trace))
        return ReplaySession(
            replay_id=self._id_gen.new_trace_id(),
            source_trace_id=trace.trace_id,
            mode=mode,
            created_at=self._clock.now_ns(),
            initial_state=initial_state(),
            steps=steps,
            result=ReplayResult(
                status=trace.status,
                output=dict(trace.output),
                total_steps=len(steps),
            ),
        )
