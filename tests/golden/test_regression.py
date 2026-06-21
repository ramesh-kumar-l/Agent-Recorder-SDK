"""Golden regression harness.

A committed golden baseline trace (``baseline_trace.json``) is the frozen
"known-good" behaviour. We diff it against the trace the current code produces
(``build``): a clean diff means no regression, while any change surfaces as
added/removed/modified/moved span diffs. This is the Phase-3 regression
framework — assert a candidate matches a golden baseline. See
project-memory-bank/08-diff-model.md and 15-testing-strategy.md.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from agent_recorder.application.diff.engine import DiffEngine
from agent_recorder.domain.diff import ChangeKind
from agent_recorder.domain.trace import Trace
from agent_recorder.serialization.json_codec import trace_from_dict
from agent_recorder.testing import FrozenClock, SequenceIdGen

_HERE = Path(__file__).parent


def _load_build():  # type: ignore[no-untyped-def]
    spec = importlib.util.spec_from_file_location(
        "_gen_baseline", _HERE / "_gen_baseline.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build


def _golden_baseline() -> Trace:
    data = json.loads((_HERE / "baseline_trace.json").read_text(encoding="utf-8"))
    return trace_from_dict(data)


def _engine() -> DiffEngine:
    return DiffEngine(
        clock=FrozenClock(start_ns=1_000),
        id_gen=SequenceIdGen(time_ms=1),
        store=None,  # type: ignore[arg-type]  # diff_traces never touches the store
    )


def test_current_output_matches_golden_baseline() -> None:
    build = _load_build()
    candidate = build("CANDIDATE")
    diff = _engine().diff_traces(_golden_baseline(), candidate)
    assert diff.is_clean, f"regression vs golden baseline: {diff.changed_spans()}"


def test_harness_detects_a_regression() -> None:
    build = _load_build()
    baseline = _golden_baseline()

    # Simulate a regression: the candidate drifts (temperature changed).
    candidate = build("CANDIDATE")
    drifted_spans = tuple(
        span
        if span.name != "openai.chat"
        else _with_attrs(span, {"model": "gpt-4o", "params": {"temperature": 0.9}})
        for span in candidate.spans
    )
    drifted = Trace(
        trace_id=candidate.trace_id,
        name=candidate.name,
        started_at=candidate.started_at,
        ended_at=candidate.ended_at,
        spans=drifted_spans,
        output=candidate.output,
    )

    diff = _engine().diff_traces(baseline, drifted)
    assert diff.has_changes
    assert diff.summary.modified == 1
    (modified,) = (
        d for d in diff.changed_spans() if d.change is ChangeKind.MODIFIED
    )
    (fd,) = modified.field_deltas
    assert fd.path == "attributes.params.temperature"
    assert fd.left == 0.2 and fd.right == 0.9


def _with_attrs(span, attributes):  # type: ignore[no-untyped-def]
    from dataclasses import replace

    return replace(span, attributes=attributes)
