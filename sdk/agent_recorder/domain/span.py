"""The Span aggregate: one unit of work within a trace.

Spans form a tree via ``parent_span_id`` and are ordered by their ULID
``span_id`` (creation order). A Span is immutable once built; the capture layer
uses a mutable builder (application/builders.py) that emits one of these on end.
See project-memory-bank/06-trace-model.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from agent_recorder.domain.ids import SpanId
from agent_recorder.domain.value_objects import ErrorInfo, Status


class SpanKind(str, Enum):
    """The semantic category of a span. Drives kind-specific attributes."""

    LLM = "llm"
    TOOL = "tool"
    RETRIEVAL = "retrieval"
    DECISION = "decision"
    MEMORY = "memory"
    AGENT = "agent"
    CUSTOM = "custom"


@dataclass(frozen=True, slots=True)
class Event:
    """A timestamped point-in-time event within a span."""

    ts: int  # epoch nanoseconds, UTC
    name: str
    data: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Span:
    """An immutable record of one unit of work.

    Timestamps are epoch nanoseconds (UTC). ``attributes`` holds kind-specific
    fields (e.g. ``provider``/``model`` for llm, ``tool_name`` for tool); large
    payloads are referenced by ``*_ref`` keys rather than inlined when blob
    offloading is enabled (see project-memory-bank/09-storage-model.md).
    """

    span_id: SpanId
    kind: SpanKind
    name: str
    started_at: int
    ended_at: int | None = None
    parent_span_id: SpanId | None = None
    status: Status = Status.OK
    attributes: dict[str, Any] = field(default_factory=dict)
    events: tuple[Event, ...] = ()
    error: ErrorInfo | None = None

    @property
    def duration_ns(self) -> int | None:
        if self.ended_at is None:
            return None
        return self.ended_at - self.started_at

    @property
    def duration_ms(self) -> float | None:
        ns = self.duration_ns
        return None if ns is None else ns / 1_000_000
