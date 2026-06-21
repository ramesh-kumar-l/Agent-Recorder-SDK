"""Span alignment across two traces.

Spans are aligned by a stable structural key ``(parent_path, kind, name,
ordinal)`` where ``parent_path`` is the (kind, name) chain from the root to the
span's parent and ``ordinal`` disambiguates siblings that share the same
(parent_path, kind, name), assigned in deterministic timeline order. Keys present
in both traces are candidate pairs; keys unique to one side are leftovers that
move detection (by content hash) reconciles. See
project-memory-bank/08-diff-model.md.
"""

from __future__ import annotations

from dataclasses import dataclass

from agent_recorder.application.replay.timeline import order_spans
from agent_recorder.domain.ids import SpanId
from agent_recorder.domain.span import Span
from agent_recorder.domain.trace import Trace

AlignKey = tuple[tuple[tuple[str, str], ...], str, str, int]


@dataclass(frozen=True, slots=True)
class Alignment:
    """The result of aligning two traces' spans."""

    matched: tuple[tuple[Span, Span], ...]  # (left, right) sharing a key
    left_only: tuple[Span, ...]
    right_only: tuple[Span, ...]


def keyed_spans(trace: Trace) -> dict[AlignKey, Span]:
    """Map each span of ``trace`` to its stable alignment key."""
    by_id = {s.span_id: s for s in trace.spans}
    counters: dict[tuple[tuple[tuple[str, str], ...], str, str], int] = {}
    keyed: dict[AlignKey, Span] = {}
    for span in order_spans(trace):
        parent_path = _parent_path(span, by_id)
        group = (parent_path, span.kind.value, span.name)
        ordinal = counters.get(group, 0)
        counters[group] = ordinal + 1
        keyed[(parent_path, span.kind.value, span.name, ordinal)] = span
    return keyed


def align(left: Trace, right: Trace) -> Alignment:
    """Align the spans of two traces by their structural keys."""
    lkeys = keyed_spans(left)
    rkeys = keyed_spans(right)
    shared = sorted(lkeys.keys() & rkeys.keys())
    matched = tuple((lkeys[k], rkeys[k]) for k in shared)
    left_only = tuple(lkeys[k] for k in sorted(lkeys.keys() - rkeys.keys()))
    right_only = tuple(rkeys[k] for k in sorted(rkeys.keys() - lkeys.keys()))
    return Alignment(matched=matched, left_only=left_only, right_only=right_only)


def _parent_path(
    span: Span, by_id: dict[SpanId, Span]
) -> tuple[tuple[str, str], ...]:
    """The (kind, name) chain from the root down to the span's parent."""
    chain: list[tuple[str, str]] = []
    parent_id = span.parent_span_id
    while parent_id is not None:
        parent = by_id.get(parent_id)
        if parent is None:  # dangling parent ref; stop walking
            break
        chain.append((parent.kind.value, parent.name))
        parent_id = parent.parent_span_id
    chain.reverse()
    return tuple(chain)
