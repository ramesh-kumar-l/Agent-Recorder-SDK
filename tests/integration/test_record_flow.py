"""End-to-end capture: spans, totals, redaction, persistence, robustness."""

from __future__ import annotations

import pytest

from agent_recorder.adapters.storage.local_json_store import LocalJSONStore
from agent_recorder.application.recorder import Recorder
from agent_recorder.domain.value_objects import Status
from agent_recorder.redaction.default_redactor import NoopRedactor
from agent_recorder.testing import FrozenClock, SequenceIdGen


def test_records_spans_and_rolls_up_totals(recorder_plain: Recorder) -> None:
    with recorder_plain.record("agent.run", input={"q": "hi"}) as trace:
        with trace.span("llm", name="openai.chat") as span:
            span.set(model="gpt-4o", token_usage={"prompt": 10, "completion": 5})
        with trace.span("tool", name="search"):
            pass
        trace.set_output(answer="ok")
    stored = recorder_plain.get(trace.trace_id)
    assert stored is not None
    assert stored.status is Status.OK
    assert len(stored.spans) == 2
    assert stored.totals.tokens.total == 15
    assert stored.output == {"answer": "ok"}


def test_nested_spans_link_to_parent(recorder_plain: Recorder) -> None:
    with recorder_plain.record("agent.run") as trace:  # noqa: SIM117
        with trace.span("agent", name="planner") as parent:  # noqa: SIM117
            with trace.span("llm", name="step"):
                pass
            child_parent = trace.spans[0].parent_span_id
    stored = recorder_plain.get(trace.trace_id)
    assert stored is not None
    assert child_parent == parent.span_id


def test_redaction_applied_before_persistence(recorder: Recorder) -> None:
    with recorder.record("agent.run", input={"email": "a@b.com"}) as trace:
        pass
    stored = recorder.get(trace.trace_id)
    assert stored is not None
    assert "a@b.com" not in str(stored.input)
    assert stored.redactions  # auditable record present


def test_exception_in_block_sets_error_and_reraises(recorder: Recorder) -> None:
    with pytest.raises(ValueError):  # noqa: SIM117
        with recorder.record("agent.run") as trace:
            raise ValueError("boom")
    stored = recorder.get(trace.trace_id)
    assert stored is not None
    assert stored.status is Status.ERROR


def test_span_exception_recorded_without_suppression(recorder_plain: Recorder) -> None:
    with recorder_plain.record("agent.run") as trace:  # noqa: SIM117
        with pytest.raises(RuntimeError):
            with trace.span("tool", name="flaky"):
                raise RuntimeError("nope")
    stored = recorder_plain.get(trace.trace_id)
    assert stored is not None
    assert stored.spans[0].status is Status.ERROR
    assert stored.spans[0].error is not None


def test_store_failure_never_crashes_host(tmp_path, caplog) -> None:  # type: ignore[no-untyped-def]
    class BrokenStore(LocalJSONStore):
        def put(self, trace):  # type: ignore[no-untyped-def]
            raise OSError("disk full")

    rec = Recorder(
        clock=FrozenClock(),
        id_gen=SequenceIdGen(time_ms=1),
        store=BrokenStore(tmp_path),
        redactor=NoopRedactor(),
    )
    # Must not raise even though persistence fails.
    with rec.record("agent.run"):
        pass
    assert any("finalize" in r.message for r in caplog.records)


def test_sampling_zero_drops_ok_but_keeps_errors(tmp_path) -> None:  # type: ignore[no-untyped-def]
    rec = Recorder(
        clock=FrozenClock(),
        id_gen=SequenceIdGen(time_ms=1),
        store=LocalJSONStore(tmp_path),
        redactor=NoopRedactor(),
        sampling=0.0,
    )
    with rec.record("ok.run") as ok_trace:
        pass
    assert rec.get(ok_trace.trace_id) is None  # sampled out

    with pytest.raises(ValueError):  # noqa: SIM117
        with rec.record("err.run") as err_trace:
            raise ValueError("x")
    assert rec.get(err_trace.trace_id) is not None  # errors always kept
