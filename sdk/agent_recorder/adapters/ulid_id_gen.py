"""UlidIdGen: production IdGen producing monotonic ULIDs.

Monotonicity guarantees that ids minted within the same millisecond still sort
in creation order: when the timestamp has not advanced we increment the random
component instead of drawing a fresh one. Thread-safe for concurrent spans.
See adrs/0002-ulid-identifiers.md.
"""

from __future__ import annotations

import secrets
import threading
from collections.abc import Callable

from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.ulid import MAX_RANDOM, encode
from agent_recorder.ports.clock import Clock

_NS_PER_MS = 1_000_000


class UlidIdGen:
    """Generates time-sortable, monotonic ULID identifiers."""

    def __init__(
        self, clock: Clock, *, rand_bits: Callable[[int], int] = secrets.randbits
    ) -> None:
        self._clock = clock
        self._rand_bits = rand_bits
        self._lock = threading.Lock()
        self._last_ms = 0
        self._last_rand = 0

    def _next(self) -> str:
        ms = self._clock.now_ns() // _NS_PER_MS
        with self._lock:
            if ms <= self._last_ms:
                ms = self._last_ms
                rand = self._last_rand + 1
                if rand > MAX_RANDOM:  # extremely rare; roll into next ms
                    ms += 1
                    rand = self._rand_bits(80)
            else:
                rand = self._rand_bits(80)
            self._last_ms = ms
            self._last_rand = rand
        return encode(ms, rand)

    def new_trace_id(self) -> TraceId:
        return TraceId(self._next())

    def new_span_id(self) -> SpanId:
        return SpanId(self._next())
