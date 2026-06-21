"""Quickstart: record a tiny agent run in ~10 lines.

Run it::

    python examples/quickstart.py

Then inspect the result::

    agent-recorder list
    agent-recorder show <trace_id>
"""

from __future__ import annotations

import agent_recorder as ar


def main() -> None:
    # Optional: redact emails; default store is .agent-recorder/ (zero-config).
    ar.configure(redact=["email"])

    with ar.record("support-agent.run", input={"question": "Where is my order?"}) as trace:
        with trace.span("retrieval", name="kb.search") as r:
            r.set(source="faq", result_ids=["faq-12", "faq-7"])

        with trace.span("llm", name="openai.chat") as llm:
            llm.set(
                provider="openai",
                model="gpt-4o",
                token_usage={"prompt": 312, "completion": 84},
                cost={"amount": 0.0021, "currency": "USD", "source": "pricing-table"},
            )
            llm.event("first_token")

        with trace.span("decision", name="route") as d:
            d.set(decision_type="handoff", chosen="human", alternatives=["bot"])

        trace.set_output(answer="Your order ships tomorrow.")

    print(f"Recorded trace {trace.trace_id}")
    stored = ar.get_trace(trace.trace_id)
    assert stored is not None
    print(f"  spans:  {len(stored.spans)}")
    print(f"  tokens: {stored.totals.tokens.total}")
    print(f"  cost:   {stored.totals.cost.amount} {stored.totals.cost.currency}")


if __name__ == "__main__":
    main()
