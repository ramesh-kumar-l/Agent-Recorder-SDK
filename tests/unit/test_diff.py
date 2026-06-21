"""Unit tests for the diff engine: alignment, classification, deltas, codec."""

from __future__ import annotations

import pytest

from agent_recorder.application.diff.engine import DiffEngine
from agent_recorder.domain.diff import ChangeKind
from agent_recorder.domain.errors import DiffError
from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.trace import Totals, Trace
from agent_recorder.domain.value_objects import Cost, Status, TokenUsage
from agent_recorder.serialization.diff_codec import diff_from_dict, diff_to_dict
from agent_recorder.testing import FrozenClock, SequenceIdGen


def _span(
    span_id: str,
    kind: SpanKind,
    name: str,
    started: int,
    *,
    parent: str | None = None,
    status: Status = Status.OK,
    **attrs: object,
) -> Span:
    return Span(
        span_id=SpanId(span_id),
        kind=kind,
        name=name,
        started_at=started,
        ended_at=started + 100,
        parent_span_id=None if parent is None else SpanId(parent),
        status=status,
        attributes=dict(attrs),
    )


def _trace(trace_id: str, spans: tuple[Span, ...], **kw: object) -> Trace:
    return Trace(
        trace_id=TraceId(trace_id),
        name="agent.run",
        started_at=50,
        ended_at=1000,
        spans=spans,
        **kw,  # type: ignore[arg-type]
    )


class _NullStore:
    def __init__(self, traces: dict[str, Trace] | None = None) -> None:
        self._traces = traces or {}

    def put(self, trace: Trace) -> None: ...
    def get(self, trace_id: TraceId) -> Trace | None:
        return self._traces.get(str(trace_id))
    def list_ids(self) -> list[TraceId]:
        return [TraceId(k) for k in self._traces]
    def delete(self, trace_id: TraceId) -> bool:
        return False


def _engine(store: _NullStore | None = None) -> DiffEngine:
    return DiffEngine(
        clock=FrozenClock(start_ns=9_000),
        id_gen=SequenceIdGen(time_ms=3),
        store=store or _NullStore(),
    )


def test_identical_traces_are_clean() -> None:
    spans = (_span("A", SpanKind.LLM, "chat", 100, temperature=0.2),)
    diff = _engine().diff_traces(_trace("L", spans), _trace("R", spans))
    assert diff.is_clean
    assert not diff.has_changes
    assert diff.summary.unchanged == 1
    assert diff.changed_spans() == ()


def test_modified_attribute_produces_field_delta() -> None:
    left = (_span("A", SpanKind.LLM, "chat", 100, params={"temperature": 0.2}),)
    right = (_span("A", SpanKind.LLM, "chat", 100, params={"temperature": 0.7}),)
    diff = _engine().diff_traces(_trace("L", left), _trace("R", right))
    assert diff.summary.modified == 1
    (sd,) = diff.changed_spans()
    assert sd.change is ChangeKind.MODIFIED
    (fd,) = sd.field_deltas
    assert fd.path == "attributes.params.temperature"
    assert fd.left == 0.2 and fd.right == 0.7


def test_added_span_is_classified_added() -> None:
    left = (_span("A", SpanKind.LLM, "chat", 100),)
    right = (
        _span("A", SpanKind.LLM, "chat", 100),
        _span("B", SpanKind.TOOL, "search", 200),
    )
    diff = _engine().diff_traces(_trace("L", left), _trace("R", right))
    assert diff.summary.added == 1
    (sd,) = diff.changed_spans()
    assert sd.change is ChangeKind.ADDED
    assert sd.right_span_id == SpanId("B")
    assert sd.left_span_id is None


def test_removed_span_is_classified_removed() -> None:
    left = (
        _span("A", SpanKind.LLM, "chat", 100),
        _span("B", SpanKind.TOOL, "search", 200),
    )
    right = (_span("A", SpanKind.LLM, "chat", 100),)
    diff = _engine().diff_traces(_trace("L", left), _trace("R", right))
    assert diff.summary.removed == 1
    (sd,) = diff.changed_spans()
    assert sd.change is ChangeKind.REMOVED
    assert sd.left_span_id == SpanId("B")
    assert sd.right_span_id is None


def test_reparented_span_with_same_content_is_moved() -> None:
    left = (
        _span("P", SpanKind.AGENT, "root", 100),
        _span("C", SpanKind.TOOL, "search", 200, parent="P"),
    )
    right = (
        _span("P", SpanKind.AGENT, "root", 100),
        _span("C2", SpanKind.TOOL, "search", 200),  # now at root, same content
    )
    diff = _engine().diff_traces(_trace("L", left), _trace("R", right))
    assert diff.summary.moved == 1
    assert diff.summary.unchanged == 1  # the agent root span
    (moved,) = diff.changed_spans()
    assert moved.change is ChangeKind.MOVED
    assert moved.left_span_id == SpanId("C")
    assert moved.right_span_id == SpanId("C2")


def test_outcome_delta_captures_status_tokens_and_cost() -> None:
    left = _trace(
        "L",
        (_span("A", SpanKind.LLM, "chat", 100),),
        status=Status.OK,
        totals=Totals(
            tokens=TokenUsage(prompt=8, completion=2), cost=Cost(amount=0.001)
        ),
    )
    right = _trace(
        "R",
        (_span("A", SpanKind.LLM, "chat", 100),),
        status=Status.ERROR,
        totals=Totals(
            tokens=TokenUsage(prompt=20, completion=10), cost=Cost(amount=0.003)
        ),
    )
    delta = _engine().diff_traces(left, right).outcome_delta
    assert delta.status_changed
    assert delta.left_status is Status.OK and delta.right_status is Status.ERROR
    assert delta.token_delta == 20
    assert delta.cost_delta == pytest.approx(0.002)


def test_diff_does_not_mutate_sources() -> None:
    spans = (_span("A", SpanKind.LLM, "chat", 100, x=1),)
    left, right = _trace("L", spans), _trace("R", spans)
    snap = [(str(s.span_id), dict(s.attributes)) for s in left.spans]
    _engine().diff_traces(left, right)
    assert [(str(s.span_id), dict(s.attributes)) for s in left.spans] == snap


def test_codec_round_trips_exactly() -> None:
    left = (_span("A", SpanKind.LLM, "chat", 100, params={"temperature": 0.2}),)
    right = (_span("A", SpanKind.LLM, "chat", 100, params={"temperature": 0.9}),)
    diff = _engine().diff_traces(_trace("L", left), _trace("R", right))
    restored = diff_from_dict(diff_to_dict(diff))
    assert diff_to_dict(restored) == diff_to_dict(diff)


def test_diff_missing_trace_raises() -> None:
    store = _NullStore({"L": _trace("L", ())})
    with pytest.raises(DiffError, match="trace not found: R"):
        _engine(store).diff(TraceId("L"), TraceId("R"))
