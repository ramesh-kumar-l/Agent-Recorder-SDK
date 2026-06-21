"""Property-based invariants: ULID, timestamps, token math, trace round-trip."""

from __future__ import annotations

from typing import Any

from hypothesis import given
from hypothesis import strategies as st

from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.trace import Trace
from agent_recorder.domain.ulid import MAX_RANDOM, MAX_TIME, decode_time, encode, is_valid
from agent_recorder.domain.value_objects import TokenUsage
from agent_recorder.serialization.json_codec import trace_from_dict, trace_to_dict
from agent_recorder.serialization.timefmt import iso_to_ns, ns_to_iso

# A bound that keeps timestamps inside datetime's representable range (< year 2100).
_MAX_NS = 4_102_444_800_000_000_000

_json_scalars = st.none() | st.booleans() | st.integers() | st.text()
_json_values: Any = st.recursive(
    _json_scalars,
    lambda children: st.lists(children, max_size=4)
    | st.dictionaries(st.text(max_size=8), children, max_size=4),
    max_leaves=10,
)
_json_objects = st.dictionaries(st.text(max_size=8), _json_values, max_size=4)


@given(st.integers(0, MAX_TIME), st.integers(0, MAX_RANDOM))
def test_ulid_encodes_validly_and_time_round_trips(ms: int, rand: int) -> None:
    ulid = encode(ms, rand)
    assert is_valid(ulid)
    assert decode_time(ulid) == ms


@given(st.integers(0, MAX_TIME), st.integers(0, MAX_TIME))
def test_ulid_order_follows_time(a: int, b: int) -> None:
    if a < b:
        assert encode(a, 0) < encode(b, 0)


@given(st.integers(0, _MAX_NS))
def test_timestamp_round_trips(ns: int) -> None:
    assert iso_to_ns(ns_to_iso(ns)) == ns


@given(
    st.integers(0, 10_000),
    st.integers(0, 10_000),
    st.integers(0, 10_000),
    st.integers(0, 10_000),
)
def test_token_addition_is_componentwise(p1: int, c1: int, p2: int, c2: int) -> None:
    total = TokenUsage(p1, c1) + TokenUsage(p2, c2)
    assert total.prompt == p1 + p2
    assert total.completion == c1 + c2


@st.composite
def _spans(draw: st.DrawFn) -> tuple[Span, ...]:
    out: list[Span] = []
    for i in range(draw(st.integers(0, 4))):
        out.append(
            Span(
                span_id=SpanId(encode(1, i + 1)),
                kind=draw(st.sampled_from(list(SpanKind))),
                name=draw(st.text(max_size=12)),
                started_at=draw(st.integers(0, _MAX_NS)),
                ended_at=draw(st.integers(0, _MAX_NS)),
                attributes=draw(_json_objects),
            )
        )
    return tuple(out)


@st.composite
def _traces(draw: st.DrawFn) -> Trace:
    return Trace(
        trace_id=TraceId(encode(1, 1)),
        name=draw(st.text(max_size=12)),
        started_at=draw(st.integers(0, _MAX_NS)),
        ended_at=draw(st.integers(0, _MAX_NS)),
        input=draw(_json_objects),
        output=draw(_json_objects),
        metadata=draw(_json_objects),
        attributes=draw(_json_objects),
        spans=draw(_spans()),
    )


@given(_traces())
def test_trace_round_trips_through_dict(trace: Trace) -> None:
    assert trace_from_dict(trace_to_dict(trace)) == trace
