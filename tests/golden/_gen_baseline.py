"""One-off generator for the golden baseline trace fixture.

Run with ``uv run python tests/golden/_gen_baseline.py``. Kept in-repo so the
golden file can be regenerated deterministically if the trace schema evolves.
The trace built here must mirror ``build_candidate`` in test_regression.py.
"""

from __future__ import annotations

import pathlib

from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.trace import Trace
from agent_recorder.serialization.json_codec import pretty_bytes, trace_to_dict


def build(trace_id: str) -> Trace:
    spans = (
        Span(
            span_id=SpanId("AAA"),
            kind=SpanKind.AGENT,
            name="orchestrator",
            started_at=1_700_000_000_000_000_000,
            ended_at=1_700_000_000_900_000_000,
        ),
        Span(
            span_id=SpanId("BBB"),
            kind=SpanKind.LLM,
            name="openai.chat",
            started_at=1_700_000_000_100_000_000,
            ended_at=1_700_000_000_400_000_000,
            parent_span_id=SpanId("AAA"),
            attributes={"model": "gpt-4o", "params": {"temperature": 0.2}},
        ),
        Span(
            span_id=SpanId("CCC"),
            kind=SpanKind.TOOL,
            name="search",
            started_at=1_700_000_000_500_000_000,
            ended_at=1_700_000_000_700_000_000,
            parent_span_id=SpanId("AAA"),
            attributes={"query": "orders"},
        ),
    )
    return Trace(
        trace_id=TraceId(trace_id),
        name="support-agent.run",
        started_at=1_700_000_000_000_000_000,
        ended_at=1_700_000_000_900_000_000,
        spans=spans,
        output={"answer": "ships tomorrow"},
    )


if __name__ == "__main__":
    path = pathlib.Path(__file__).with_name("baseline_trace.json")
    path.write_bytes(pretty_bytes(trace_to_dict(build("GOLDEN-BASELINE"))))
    print(f"wrote {path}")
