"""End-to-end: record a trace, then replay it from the store."""

from __future__ import annotations

from pathlib import Path

import agent_recorder as ar
from agent_recorder.application.recorder import Recorder
from agent_recorder.application.replay.cursor import ReplayCursor
from agent_recorder.application.replay.engine import ReplayEngine
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.replay import ReplayMode
from agent_recorder.domain.value_objects import Status


def _record_sample(recorder_plain: Recorder) -> TraceId:
    with recorder_plain.record("agent.run", input={"q": "hi"}) as trace:
        with trace.span("llm", name="openai.chat") as span:
            span.set(model="gpt-4o", token_usage={"prompt": 12, "completion": 8})
        with trace.span("tool", name="search"):
            pass
        trace.set_output(answer="ok")
    return trace.trace_id


def test_record_then_replay_reconstructs_timeline(
    recorder_plain: Recorder, replay_engine: ReplayEngine
) -> None:
    trace_id = _record_sample(recorder_plain)
    session = replay_engine.replay(trace_id)

    assert session.source_trace_id == trace_id
    assert session.step_count == 2
    assert session.result.status is Status.OK
    final = session.state_at(session.step_count - 1)
    assert final["tokens"]["total"] == 20
    assert [t["name"] for t in final["tools"]] == ["search"]


def test_cursor_step_through_via_engine(
    recorder_plain: Recorder, replay_engine: ReplayEngine
) -> None:
    trace_id = _record_sample(recorder_plain)
    cursor = ReplayCursor(replay_engine.replay(trace_id))
    first = cursor.next()
    assert first is not None and first.index == 0
    assert cursor.state()["steps_applied"] == 1


def test_facade_replay_roundtrip(tmp_path: Path) -> None:
    ar.reset()
    ar.configure(path=str(tmp_path / ".agent-recorder"), redaction_enabled=False)
    with ar.record("agent.run") as trace:  # noqa: SIM117
        with trace.span("llm", name="step"):
            pass
    session = ar.replay(str(trace.trace_id))
    assert session.step_count == 1
    assert session.mode is ReplayMode.RECONSTRUCTIVE

    cursor = ar.replay_cursor(str(trace.trace_id))
    assert cursor.next() is not None
    ar.reset()
