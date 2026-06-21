"""End-to-end: record a failing run, then explain it via the facade."""

from __future__ import annotations

from pathlib import Path

import agent_recorder as ar


def test_facade_rca_explains_a_failure(tmp_path: Path) -> None:
    ar.reset()
    ar.configure(path=str(tmp_path / ".agent-recorder"))
    try:
        with ar.record("support-agent.run", input={"q": "where is my order?"}) as trace:
            with trace.span("retrieval", name="vector.search") as r:
                r.set(result_count=0)
            with trace.span("tool", name="order_lookup"):
                raise RuntimeError("upstream 503")
    except RuntimeError:
        pass  # the SDK records the failure; it never suppresses the host error

    report = ar.rca(str(trace.trace_id))
    assert report.failed
    assert report.root_cause is not None
    assert report.root_cause.name == "order_lookup"
    codes = {f.code for f in report.findings}
    assert "span_error" in codes
    assert "empty_retrieval" in codes
    assert report.trace_id == trace.trace_id
    ar.reset()


def test_facade_rca_clean_run_has_no_root_cause(tmp_path: Path) -> None:
    ar.reset()
    ar.configure(path=str(tmp_path / ".agent-recorder"))
    with ar.record("agent.run") as trace:
        with trace.span("llm", name="openai.chat") as llm:
            llm.set(token_usage={"prompt": 10, "completion": 4})
        trace.set_output(answer="done")
    report = ar.rca(str(trace.trace_id))
    assert report.succeeded
    assert report.root_cause is None
    assert not report.has_findings
    ar.reset()
