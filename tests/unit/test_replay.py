"""Unit tests for the replay engine: ordering, state folding, codec, cursor."""

from __future__ import annotations

import pytest

from agent_recorder.application.replay.cursor import ReplayCursor
from agent_recorder.application.replay.engine import ReplayEngine
from agent_recorder.application.replay.timeline import order_spans
from agent_recorder.domain.errors import ReplayError
from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.replay import ReplayMode
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.trace import Trace
from agent_recorder.domain.value_objects import ErrorInfo, Status
from agent_recorder.serialization.replay_codec import (
    replay_from_dict,
    replay_to_dict,
)
from agent_recorder.testing import FrozenClock, SequenceIdGen


def _span(span_id: str, kind: SpanKind, started: int, **attrs: object) -> Span:
    return Span(
        span_id=SpanId(span_id),
        kind=kind,
        name=f"{kind.value}-{span_id}",
        started_at=started,
        ended_at=started + 1000,
        attributes=dict(attrs),
    )


def _trace() -> Trace:
    spans = (
        _span("B", SpanKind.TOOL, started=200),
        _span("A", SpanKind.LLM, started=100,
              token_usage={"prompt": 10, "completion": 5}),
        _span("C", SpanKind.DECISION, started=300),
    )
    return Trace(
        trace_id=TraceId("T1"),
        name="agent.run",
        started_at=50,
        ended_at=400,
        status=Status.OK,
        output={"answer": "ok"},
        spans=spans,
    )


def _engine() -> ReplayEngine:
    return ReplayEngine(
        clock=FrozenClock(start_ns=5_000),
        id_gen=SequenceIdGen(time_ms=2),
        store=_NullStore(),
    )


class _NullStore:
    def put(self, trace: Trace) -> None: ...
    def get(self, trace_id: TraceId) -> Trace | None:
        return None
    def list_ids(self) -> list[TraceId]:
        return []
    def delete(self, trace_id: TraceId) -> bool:
        return False


def test_order_spans_is_by_start_time_then_id() -> None:
    ordered = order_spans(_trace())
    assert [str(s.span_id) for s in ordered] == ["A", "B", "C"]


def test_reconstructive_replay_builds_one_step_per_span() -> None:
    session = _engine().replay_trace(_trace())
    assert session.step_count == 3
    assert session.mode is ReplayMode.RECONSTRUCTIVE
    assert session.result.status is Status.OK
    assert session.result.output == {"answer": "ok"}
    assert session.result.total_steps == 3


def test_state_accumulates_tokens_tools_and_decisions() -> None:
    session = _engine().replay_trace(_trace())
    final = session.state_at(session.step_count - 1)
    assert final["tokens"]["total"] == 15
    assert [t["span_id"] for t in final["tools"]] == ["B"]
    assert [d["span_id"] for d in final["decisions"]] == ["C"]
    assert final["steps_applied"] == 3


def test_initial_state_is_empty_before_first_step() -> None:
    session = _engine().replay_trace(_trace())
    assert session.state_at(-1)["steps_applied"] == 0
    assert session.state_at(-1)["tokens"]["total"] == 0


def test_state_before_first_step_matches_initial_state() -> None:
    session = _engine().replay_trace(_trace())
    assert session.step_at(0).state_before == session.initial_state


def test_error_span_is_recorded_in_state() -> None:
    spans = (
        Span(
            span_id=SpanId("X"),
            kind=SpanKind.TOOL,
            name="flaky",
            started_at=100,
            ended_at=200,
            status=Status.ERROR,
            error=ErrorInfo(type="RuntimeError", message="nope"),
        ),
    )
    trace = Trace(
        trace_id=TraceId("T"),
        name="run",
        started_at=50,
        ended_at=300,
        status=Status.ERROR,
        spans=spans,
    )
    session = _engine().replay_trace(trace)
    errors = session.state_at(0)["errors"]
    assert errors == [{"span_id": "X", "type": "RuntimeError", "message": "nope"}]
    assert session.result.status is Status.ERROR


def test_replay_does_not_mutate_source_trace() -> None:
    trace = _trace()
    before = trace_snapshot(trace)
    _engine().replay_trace(trace)
    assert trace_snapshot(trace) == before


def trace_snapshot(trace: Trace) -> tuple[object, ...]:
    return tuple(
        (str(s.span_id), s.kind, dict(s.attributes)) for s in trace.spans
    )


def test_live_mode_is_not_available() -> None:
    with pytest.raises(ReplayError, match="live re-execution"):
        _engine().replay_trace(_trace(), ReplayMode.LIVE)


def test_replay_missing_trace_raises() -> None:
    with pytest.raises(ReplayError, match="trace not found"):
        _engine().replay(TraceId("MISSING"))


def test_codec_round_trips_exactly() -> None:
    session = _engine().replay_trace(_trace())
    restored = replay_from_dict(replay_to_dict(session))
    assert replay_to_dict(restored) == replay_to_dict(session)


def test_cursor_walks_forward_and_back() -> None:
    session = _engine().replay_trace(_trace())
    cur = ReplayCursor(session)
    assert cur.position == -1
    assert cur.next().index == 0  # type: ignore[union-attr]
    assert cur.next().index == 1  # type: ignore[union-attr]
    assert cur.prev().index == 0  # type: ignore[union-attr]
    assert cur.prev() is None  # back before the start
    assert cur.position == -1


def test_cursor_goto_and_state() -> None:
    session = _engine().replay_trace(_trace())
    cur = ReplayCursor(session)
    step = cur.goto(2)
    assert step.index == 2
    assert cur.state()["steps_applied"] == 3
    with pytest.raises(IndexError):
        cur.goto(99)


def test_cursor_next_returns_none_at_end() -> None:
    session = _engine().replay_trace(_trace())
    cur = ReplayCursor(session)
    cur.goto(session.step_count - 1)
    assert cur.next() is None
