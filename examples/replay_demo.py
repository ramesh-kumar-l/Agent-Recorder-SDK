"""Replay demo: record a run, then deterministically replay it step by step.

Run it::

    python examples/replay_demo.py

Or replay from the CLI after recording::

    agent-recorder replay <trace_id>
"""

from __future__ import annotations

import agent_recorder as ar


def record_run() -> str:
    """Record a small multi-step agent run and return its trace id."""
    ar.configure(redaction_enabled=False)
    with ar.record("support-agent.run", input={"question": "Where is my order?"}) as t:
        with t.span("retrieval", name="kb.search") as r:
            r.set(source="faq", result_ids=["faq-12"])
        with t.span("llm", name="openai.chat") as llm:
            llm.set(model="gpt-4o", token_usage={"prompt": 312, "completion": 84})
        with t.span("decision", name="route") as d:
            d.set(chosen="human")
        t.set_output(answer="Your order ships tomorrow.")
    return str(t.trace_id)


def main() -> None:
    trace_id = record_run()
    print(f"Recorded trace {trace_id}\n")

    # Reconstructive replay: pure, offline, deterministic.
    cursor = ar.replay_cursor(trace_id)
    print("Stepping through the timeline:")
    step = cursor.next()
    while step is not None:
        tokens = cursor.state()["tokens"]["total"]
        print(f"  step {step.index}: {step.kind.value:9} {step.name:14} "
              f"tokens-so-far={tokens}")
        step = cursor.next()

    final = cursor.session.state_at(cursor.session.step_count - 1)
    print(f"\nFinal state: {final['steps_applied']} steps, "
          f"{final['tokens']['total']} tokens, "
          f"{len(final['decisions'])} decision(s).")
    print(f"Result: {cursor.session.result.status.value} -> "
          f"{cursor.session.result.output}")


if __name__ == "__main__":
    main()
