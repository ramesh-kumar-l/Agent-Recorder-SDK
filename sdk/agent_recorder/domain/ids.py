"""Identifier value types.

``TraceId`` and ``SpanId`` are ULID strings. They are modelled as ``NewType``
aliases so the type checker distinguishes them from arbitrary strings without
adding wrapper-object overhead on the capture hot path.
See project-memory-bank/05-domain-model.md.
"""

from __future__ import annotations

from typing import NewType

from agent_recorder.domain.ulid import is_valid

TraceId = NewType("TraceId", str)
SpanId = NewType("SpanId", str)


def as_trace_id(value: str) -> TraceId:
    """Validate and tag a string as a TraceId."""
    if not is_valid(value):
        raise ValueError(f"not a valid ULID trace_id: {value!r}")
    return TraceId(value)


def as_span_id(value: str) -> SpanId:
    """Validate and tag a string as a SpanId."""
    if not is_valid(value):
        raise ValueError(f"not a valid ULID span_id: {value!r}")
    return SpanId(value)
