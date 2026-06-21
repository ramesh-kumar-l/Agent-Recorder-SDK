"""The Trace aggregate root: one complete agent execution.

A Trace is append-only during capture and immutable once sealed. Corrections
create a new linked trace rather than mutating an existing one (invariant 1,
project-memory-bank/05-domain-model.md).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.schema import SCHEMA_VERSION
from agent_recorder.domain.span import Span
from agent_recorder.domain.value_objects import Cost, Redaction, Status, TokenUsage


@dataclass(frozen=True, slots=True)
class Totals:
    """Roll-up of cost, tokens and wall-clock duration across all spans."""

    tokens: TokenUsage = field(default_factory=TokenUsage)
    cost: Cost = field(default_factory=Cost)
    duration_ms: float = 0.0


@dataclass(frozen=True, slots=True)
class Trace:
    """An immutable, schema-versioned record of one agent execution."""

    trace_id: TraceId
    name: str
    started_at: int  # epoch nanoseconds, UTC
    ended_at: int | None = None
    status: Status = Status.OK
    schema_version: str = SCHEMA_VERSION
    input: dict[str, Any] = field(default_factory=dict)
    output: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)
    attributes: dict[str, Any] = field(default_factory=dict)
    spans: tuple[Span, ...] = ()
    redactions: tuple[Redaction, ...] = ()
    totals: Totals = field(default_factory=Totals)

    @property
    def duration_ns(self) -> int | None:
        if self.ended_at is None:
            return None
        return self.ended_at - self.started_at

    def find_span(self, span_id: SpanId) -> Span | None:
        return next((s for s in self.spans if s.span_id == span_id), None)

    def root_spans(self) -> tuple[Span, ...]:
        return tuple(s for s in self.spans if s.parent_span_id is None)

    def children_of(self, span_id: SpanId) -> tuple[Span, ...]:
        return tuple(s for s in self.spans if s.parent_span_id == span_id)
