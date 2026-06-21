"""End-to-end: record two traces, then diff them from the store."""

from __future__ import annotations

from pathlib import Path

import agent_recorder as ar
from agent_recorder.application.diff.engine import DiffEngine
from agent_recorder.application.recorder import Recorder
from agent_recorder.domain.diff import ChangeKind


def _record(recorder_plain: Recorder, temperature: float) -> str:
    with recorder_plain.record("agent.run", input={"q": "hi"}) as trace:
        with trace.span("llm", name="openai.chat") as span:
            span.set(params={"temperature": temperature})
        with trace.span("tool", name="search"):
            pass
        trace.set_output(answer="ok")
    return str(trace.trace_id)


def test_record_then_diff_detects_modified_span(
    recorder_plain: Recorder, diff_engine: DiffEngine
) -> None:
    from agent_recorder.domain.ids import TraceId

    left = _record(recorder_plain, 0.2)
    right = _record(recorder_plain, 0.7)
    diff = diff_engine.diff(TraceId(left), TraceId(right))

    assert diff.summary.modified == 1
    assert diff.summary.unchanged == 1  # the tool span is identical
    (modified,) = (
        d for d in diff.changed_spans() if d.change is ChangeKind.MODIFIED
    )
    assert modified.name == "openai.chat"
    (fd,) = modified.field_deltas
    assert fd.path == "attributes.params.temperature"
    assert fd.left == 0.2 and fd.right == 0.7


def test_facade_diff_roundtrip(tmp_path: Path) -> None:
    ar.reset()
    ar.configure(path=str(tmp_path / ".agent-recorder"), redaction_enabled=False)
    left = _facade_run("search")
    right = _facade_run("lookup")  # different tool name -> add + remove
    diff = ar.diff(left, right)
    assert diff.has_changes
    assert diff.summary.added == 1
    assert diff.summary.removed == 1
    ar.reset()


def _facade_run(tool_name: str) -> str:
    with ar.record("agent.run") as trace:  # noqa: SIM117
        with trace.span("tool", name=tool_name):
            pass
    return str(trace.trace_id)
