"""Clock port: the only source of time for the capture layer.

Injecting time (rather than calling ``time.time_ns`` directly) keeps capture
deterministic under test via a frozen clock. See project-memory-bank/07-replay-model.md.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class Clock(Protocol):
    """Provides the current wall-clock time in epoch nanoseconds (UTC)."""

    def now_ns(self) -> int: ...
