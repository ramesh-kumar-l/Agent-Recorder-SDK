"""IdGen port: the only source of trace/span identifiers.

Injecting id generation lets tests substitute a deterministic sequence so
traces are byte-stable. See project-memory-bank/15-testing-strategy.md.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from agent_recorder.domain.ids import SpanId, TraceId


@runtime_checkable
class IdGen(Protocol):
    """Generates time-sortable ULID identifiers."""

    def new_trace_id(self) -> TraceId: ...

    def new_span_id(self) -> SpanId: ...
