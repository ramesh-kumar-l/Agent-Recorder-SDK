"""Span/Trace domain behaviour: duration, tree navigation, immutability."""

from __future__ import annotations

import dataclasses

import pytest

from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.trace import Trace
from agent_recorder.domain.value_objects import Status


def _span(span_id: str, parent: str | None = None) -> Span:
    return Span(
        span_id=SpanId(span_id),
        kind=SpanKind.TOOL,
        name="t",
        started_at=0,
        ended_at=2_000_000,
        parent_span_id=None if parent is None else SpanId(parent),
    )


def test_span_duration_ms() -> None:
    assert _span("a").duration_ms == 2.0


def test_open_span_has_no_duration() -> None:
    span = Span(span_id=SpanId("a"), kind=SpanKind.LLM, name="x", started_at=0)
    assert span.duration_ms is None


def test_trace_tree_navigation() -> None:
    spans = (_span("root"), _span("child", parent="root"))
    trace = Trace(trace_id=TraceId("t"), name="n", started_at=0, spans=spans)
    assert trace.root_spans() == (spans[0],)
    assert trace.children_of(SpanId("root")) == (spans[1],)
    assert trace.find_span(SpanId("child")) is spans[1]
    assert trace.find_span(SpanId("missing")) is None


def test_trace_is_frozen() -> None:
    trace = Trace(trace_id=TraceId("t"), name="n", started_at=0)
    with pytest.raises(dataclasses.FrozenInstanceError):
        trace.status = Status.ERROR  # type: ignore[misc]
