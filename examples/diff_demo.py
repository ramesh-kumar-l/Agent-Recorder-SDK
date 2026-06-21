"""Diff demo: record two variants of a run, then diff them.

Run it::

    python examples/diff_demo.py

Or diff from the CLI after recording two traces::

    agent-recorder diff <baseline_id> <candidate_id>
"""

from __future__ import annotations

import agent_recorder as ar


def record_run(temperature: float, tool: str) -> str:
    """Record a small agent run and return its trace id."""
    with ar.record("support-agent.run", input={"question": "Where is my order?"}) as t:
        with t.span("llm", name="openai.chat") as llm:
            llm.set(model="gpt-4o", params={"temperature": temperature})
        with t.span("tool", name=tool) as tool_span:
            tool_span.set(query="order status")
        t.set_output(answer="Your order ships tomorrow.")
    return str(t.trace_id)


def main() -> None:
    ar.configure(redaction_enabled=False)
    baseline = record_run(temperature=0.2, tool="order_lookup")
    candidate = record_run(temperature=0.7, tool="web_search")
    print(f"baseline  = {baseline}")
    print(f"candidate = {candidate}\n")

    diff = ar.diff(baseline, candidate)
    s = diff.summary
    print(
        f"summary: {s.modified} modified, {s.added} added, "
        f"{s.removed} removed, {s.moved} moved, {s.unchanged} unchanged"
    )
    for d in diff.changed_spans():
        print(f"  [{d.change.value:8}] {d.kind.value}:{d.name}")
        for fd in d.field_deltas:
            print(f"      {fd.path}: {fd.left!r} -> {fd.right!r}")

    od = diff.outcome_delta
    print(
        f"\noutcome: status {od.left_status.value} -> {od.right_status.value}, "
        f"token_delta={od.token_delta}, cost_delta={od.cost_delta}"
    )


if __name__ == "__main__":
    main()
