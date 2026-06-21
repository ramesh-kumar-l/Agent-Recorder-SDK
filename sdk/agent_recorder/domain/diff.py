"""The TraceDiff aggregate: a deterministic comparison of two recorded traces.

A TraceDiff is a pure, immutable artifact derived from two immutable Traces. It
records how the right (candidate) trace differs from the left (baseline) one:
span-level changes (added/removed/modified/moved/unchanged), field-level deltas
for modified spans, and an outcome delta. Diffing the same pair with the same
injected ports yields a byte-identical result. See
project-memory-bank/08-diff-model.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any

from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import SpanKind
from agent_recorder.domain.value_objects import Status


class ChangeKind(str, Enum):
    """How an aligned span changed between the two traces."""

    UNCHANGED = "unchanged"
    MODIFIED = "modified"
    ADDED = "added"
    REMOVED = "removed"
    MOVED = "moved"


@dataclass(frozen=True, slots=True)
class FieldDelta:
    """A single field that differs between aligned spans.

    ``path`` is dot-joined (e.g. ``attributes.params.temperature``). A side is
    ``None`` when the field is absent there.
    """

    path: str
    left: Any
    right: Any


@dataclass(frozen=True, slots=True)
class SpanDiff:
    """How one aligned span (or unaligned add/remove) changed."""

    change: ChangeKind
    kind: SpanKind
    name: str
    left_span_id: SpanId | None = None
    right_span_id: SpanId | None = None
    field_deltas: tuple[FieldDelta, ...] = ()


@dataclass(frozen=True, slots=True)
class DiffSummary:
    """Counts of each change kind across all span diffs."""

    unchanged: int = 0
    modified: int = 0
    added: int = 0
    removed: int = 0
    moved: int = 0


@dataclass(frozen=True, slots=True)
class OutcomeDelta:
    """Trace-level outcome differences (status, tokens, cost, duration)."""

    left_status: Status
    right_status: Status
    token_delta: int = 0
    cost_delta: float = 0.0
    duration_delta_ms: float = 0.0

    @property
    def status_changed(self) -> bool:
        return self.left_status is not self.right_status


@dataclass(frozen=True, slots=True)
class TraceDiff:
    """An immutable, deterministic comparison of two recorded traces."""

    diff_id: TraceId
    left_trace_id: TraceId
    right_trace_id: TraceId
    created_at: int  # epoch nanoseconds, UTC
    summary: DiffSummary
    outcome_delta: OutcomeDelta
    span_diffs: tuple[SpanDiff, ...] = ()

    @property
    def has_changes(self) -> bool:
        """True if any span was added, removed, modified or moved."""
        s = self.summary
        return bool(s.added or s.removed or s.modified or s.moved)

    @property
    def is_clean(self) -> bool:
        """True if the two traces are structurally and field-wise identical."""
        return not self.has_changes

    def changed_spans(self) -> tuple[SpanDiff, ...]:
        """Span diffs excluding unchanged ones (the regression-relevant set)."""
        return tuple(
            d for d in self.span_diffs if d.change is not ChangeKind.UNCHANGED
        )
