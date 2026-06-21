"""Public facade: configure, record, record_fn, instrument no-op."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from pathlib import Path

import pytest

import agent_recorder as ar


@pytest.fixture(autouse=True)
def _isolate(tmp_path: Path) -> Iterator[None]:
    ar.reset()
    ar.configure(path=str(tmp_path / ".agent-recorder"))
    yield
    ar.reset()


def test_record_context_manager_persists() -> None:
    with ar.record("demo.run", input={"q": "hi"}) as trace, trace.span("llm", name="chat"):
        pass
    assert ar.get_trace(trace.trace_id) is not None
    assert trace.trace_id in ar.list_traces()


def test_record_fn_captures_io() -> None:
    @ar.record_fn(name="adder")
    def add(a: int, b: int) -> int:
        return a + b

    assert add(2, 3) == 5
    trace_id = ar.list_traces()[0]
    trace = ar.get_trace(trace_id)
    assert trace is not None
    assert trace.name == "adder"
    assert trace.output == {"result": 5}


def test_record_fn_handles_non_serializable_args() -> None:
    @ar.record_fn()
    def takes_object(obj: object) -> str:
        return "done"

    assert takes_object(object()) == "done"  # must not raise


def test_export_via_facade() -> None:
    with ar.record("demo.run"):
        pass
    trace_id = ar.list_traces()[0]
    data = ar.export(trace_id, "json")
    assert data is not None and b'"trace_id"' in data


def test_instrument_is_safe_noop(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.WARNING, logger="agent_recorder"):
        ar.instrument("openai")
    assert any("not available" in r.message for r in caplog.records)


def test_configure_rejects_unknown_option() -> None:
    with pytest.raises(TypeError):
        ar.configure(nonsense=True)
