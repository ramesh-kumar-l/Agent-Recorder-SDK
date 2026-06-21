"""Deterministic timeline ordering of a trace's spans.

The replay timeline is the spans in execution order: primarily by start time,
then by ULID ``span_id`` to break ties. Because a parent span opens before its
children in the capture builder, ``started_at`` ordering already places parents
before their children; the ``span_id`` tie-break keeps the order total and
stable regardless of clock resolution. See project-memory-bank/07-replay-model.md.
"""

from __future__ import annotations

from agent_recorder.domain.span import Span
from agent_recorder.domain.trace import Trace


def order_spans(trace: Trace) -> list[Span]:
    """Return the trace's spans in deterministic execution (timeline) order."""
    return sorted(trace.spans, key=_timeline_key)


def _timeline_key(span: Span) -> tuple[int, str]:
    return (span.started_at, str(span.span_id))
