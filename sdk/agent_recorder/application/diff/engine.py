"""DiffEngine: the Diff use case.

Loads two stored traces and produces an immutable ``TraceDiff``. Aligned spans
are classified ``unchanged``/``modified``; structurally unaligned spans are
reconciled by content hash into ``moved`` pairs, with the remainder reported as
``removed`` (left-only) or ``added`` (right-only). Diffing is pure and offline
and never mutates the source traces. Determinism comes from injected ports — a
frozen Clock/IdGen yields a byte-identical diff. See
project-memory-bank/08-diff-model.md and 13-api-contracts.md.
"""

from __future__ import annotations

from agent_recorder.application.diff.alignment import align
from agent_recorder.application.diff.signature import (
    content_hash,
    field_deltas,
)
from agent_recorder.domain.diff import (
    ChangeKind,
    DiffSummary,
    OutcomeDelta,
    SpanDiff,
    TraceDiff,
)
from agent_recorder.domain.errors import DiffError
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.span import Span
from agent_recorder.domain.trace import Trace
from agent_recorder.ports.clock import Clock
from agent_recorder.ports.id_gen import IdGen
from agent_recorder.ports.store import TraceStore


class DiffEngine:
    """Produces TraceDiffs from pairs of stored traces."""

    def __init__(self, *, clock: Clock, id_gen: IdGen, store: TraceStore) -> None:
        self._clock = clock
        self._id_gen = id_gen
        self._store = store

    def diff(self, left_id: TraceId, right_id: TraceId) -> TraceDiff:
        """Diff two stored traces by id. Raises DiffError if either is missing."""
        left = self._store.get(left_id)
        if left is None:
            raise DiffError(f"trace not found: {left_id}")
        right = self._store.get(right_id)
        if right is None:
            raise DiffError(f"trace not found: {right_id}")
        return self.diff_traces(left, right)

    def diff_traces(self, left: Trace, right: Trace) -> TraceDiff:
        """Diff two in-memory traces (does not touch the store)."""
        span_diffs = _span_diffs(left, right)
        return TraceDiff(
            diff_id=self._id_gen.new_trace_id(),
            left_trace_id=left.trace_id,
            right_trace_id=right.trace_id,
            created_at=self._clock.now_ns(),
            summary=_summarise(span_diffs),
            outcome_delta=_outcome_delta(left, right),
            span_diffs=span_diffs,
        )


def _span_diffs(left: Trace, right: Trace) -> tuple[SpanDiff, ...]:
    alignment = align(left, right)
    diffs: list[SpanDiff] = []

    for lspan, rspan in alignment.matched:
        deltas = field_deltas(lspan, rspan)
        diffs.append(
            SpanDiff(
                change=ChangeKind.MODIFIED if deltas else ChangeKind.UNCHANGED,
                kind=rspan.kind,
                name=rspan.name,
                left_span_id=lspan.span_id,
                right_span_id=rspan.span_id,
                field_deltas=deltas,
            )
        )

    diffs.extend(_reconcile_moves(alignment.left_only, alignment.right_only))
    diffs.sort(key=_diff_sort_key)
    return tuple(diffs)


def _reconcile_moves(
    left_only: tuple[Span, ...], right_only: tuple[Span, ...]
) -> list[SpanDiff]:
    """Pair leftover spans with identical content as moves; rest are add/remove."""
    remaining_right = list(right_only)
    diffs: list[SpanDiff] = []
    for lspan in left_only:
        match = _take_by_hash(remaining_right, content_hash(lspan))
        if match is not None:
            diffs.append(
                SpanDiff(
                    change=ChangeKind.MOVED,
                    kind=lspan.kind,
                    name=lspan.name,
                    left_span_id=lspan.span_id,
                    right_span_id=match.span_id,
                )
            )
        else:
            diffs.append(
                SpanDiff(
                    change=ChangeKind.REMOVED,
                    kind=lspan.kind,
                    name=lspan.name,
                    left_span_id=lspan.span_id,
                )
            )
    for rspan in remaining_right:
        diffs.append(
            SpanDiff(
                change=ChangeKind.ADDED,
                kind=rspan.kind,
                name=rspan.name,
                right_span_id=rspan.span_id,
            )
        )
    return diffs


def _take_by_hash(candidates: list[Span], digest: str) -> Span | None:
    for i, span in enumerate(candidates):
        if content_hash(span) == digest:
            return candidates.pop(i)
    return None


def _summarise(diffs: tuple[SpanDiff, ...]) -> DiffSummary:
    counts = {kind: 0 for kind in ChangeKind}
    for d in diffs:
        counts[d.change] += 1
    return DiffSummary(
        unchanged=counts[ChangeKind.UNCHANGED],
        modified=counts[ChangeKind.MODIFIED],
        added=counts[ChangeKind.ADDED],
        removed=counts[ChangeKind.REMOVED],
        moved=counts[ChangeKind.MOVED],
    )


def _outcome_delta(left: Trace, right: Trace) -> OutcomeDelta:
    return OutcomeDelta(
        left_status=left.status,
        right_status=right.status,
        token_delta=right.totals.tokens.total - left.totals.tokens.total,
        cost_delta=round(right.totals.cost.amount - left.totals.cost.amount, 10),
        duration_delta_ms=round(
            right.totals.duration_ms - left.totals.duration_ms, 6
        ),
    )


def _diff_sort_key(d: SpanDiff) -> tuple[str, str, str, str]:
    return (
        d.kind.value,
        d.name,
        d.left_span_id or "",
        d.right_span_id or "",
    )
