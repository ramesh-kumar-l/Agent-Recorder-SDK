"""Serialization: timestamp precision, round-trip equality, determinism."""

from __future__ import annotations

from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import Event, Span, SpanKind
from agent_recorder.domain.trace import Totals, Trace
from agent_recorder.domain.value_objects import Cost, ErrorInfo, Status, TokenUsage
from agent_recorder.serialization.json_codec import (
    canonical_bytes,
    trace_from_dict,
    trace_to_dict,
)
from agent_recorder.serialization.timefmt import iso_to_ns, ns_to_iso


def test_nanosecond_precision_preserved() -> None:
    ns = 1_700_000_000_123_456_789
    assert iso_to_ns(ns_to_iso(ns)) == ns


def _rich_trace() -> Trace:
    span = Span(
        span_id=SpanId("01J0000000000000000000000A"),
        kind=SpanKind.LLM,
        name="openai.chat",
        started_at=1_700_000_000_000_000_000,
        ended_at=1_700_000_000_500_000_000,
        status=Status.OK,
        attributes={"provider": "openai", "token_usage": {"prompt": 3, "completion": 2}},
        events=(Event(ts=1_700_000_000_100_000_000, name="first_token", data={"i": 1}),),
        error=ErrorInfo(type="X", message="boom", stack="trace"),
    )
    return Trace(
        trace_id=TraceId("01J0000000000000000000000T"),
        name="agent.run",
        started_at=1_700_000_000_000_000_000,
        ended_at=1_700_000_000_500_000_000,
        status=Status.ERROR,
        input={"q": "hi"},
        output={"a": "yo"},
        metadata={"env": "test"},
        spans=(span,),
        totals=Totals(TokenUsage(3, 2), Cost(0.01, "USD", "provider"), 500.0),
    )


def test_trace_round_trips_exactly() -> None:
    trace = _rich_trace()
    assert trace_from_dict(trace_to_dict(trace)) == trace


def test_canonical_bytes_are_stable_and_sorted() -> None:
    a = canonical_bytes({"b": 1, "a": 2})
    b = canonical_bytes({"a": 2, "b": 1})
    assert a == b == b'{"a":2,"b":1}'
