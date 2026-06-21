"""Deterministic test doubles for Clock and IdGen.

These let tests produce byte-stable traces and underpin the determinism harness
used by replay/diff in later phases. Public so SDK users can write their own
deterministic tests too. See project-memory-bank/15-testing-strategy.md.
"""

from __future__ import annotations

from itertools import count

from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.ulid import encode


class FrozenClock:
    """A clock that advances by a fixed step on every read."""

    def __init__(self, start_ns: int = 0, step_ns: int = 1_000_000) -> None:
        self._now = start_ns
        self._step = step_ns

    def now_ns(self) -> int:
        value = self._now
        self._now += self._step
        return value


class SequenceIdGen:
    """Deterministic ULID generator: ids increment predictably."""

    def __init__(self, time_ms: int = 0) -> None:
        self._time_ms = time_ms
        self._trace = count(1)
        self._span = count(1)

    def new_trace_id(self) -> TraceId:
        return TraceId(encode(self._time_ms, next(self._trace)))

    def new_span_id(self) -> SpanId:
        return SpanId(encode(self._time_ms, next(self._span)))
