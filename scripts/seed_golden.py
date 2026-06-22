"""Seed the store with 10 *golden* examples that exercise every feature.

Usage::

    python scripts/seed_golden.py [path]      # default: .agent-recorder

Each example is a realistic agent run chosen to make one capability inspectable:
clean runs (replay), a baseline/candidate pair (diff), failing runs (RCA), a
multi-agent tree, cost/timeout edge cases, and a context snapshot. The script
prints a labelled table and writes ``<path>/golden_manifest.json`` mapping each
label to the id it produced, so the docs and CLI walkthroughs can reference them.

Verify afterwards::

    agent-recorder list
    agent-recorder show  <clean-run-id>
    agent-recorder rca   <failing-tool-id>
    agent-recorder diff  <clean-run-id> <improved-candidate-id>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import agent_recorder as ar


def _clean_support_run() -> str:
    """1. Clean retrieval -> llm -> decision run. Baseline for diff & replay."""
    with ar.record("support-agent.run", input={"q": "where is my order?"}) as t:
        with t.span("retrieval", name="kb.search") as r:
            r.set(source="faq", result_ids=["faq-12", "faq-7"], result_count=2)
        with t.span("llm", name="openai.chat") as llm:
            llm.set(
                provider="openai",
                model="gpt-4o",
                token_usage={"prompt": 312, "completion": 84},
                cost={"amount": 0.0021, "currency": "USD", "source": "pricing-table"},
            )
            llm.event("first_token")
        with t.span("decision", name="route") as d:
            d.set(decision_type="route", chosen="bot", alternatives=["human"])
        t.set_output(answer="Your order ships tomorrow.")
    return str(t.trace_id)


def _improved_candidate() -> str:
    """2. Same shape, cheaper model + fewer tokens. The diff candidate vs #1."""
    with ar.record("support-agent.run", input={"q": "where is my order?"}) as t:
        with t.span("retrieval", name="kb.search") as r:
            r.set(source="faq", result_ids=["faq-12"], result_count=1)
        with t.span("llm", name="openai.chat") as llm:
            llm.set(
                provider="openai",
                model="gpt-4o-mini",
                token_usage={"prompt": 180, "completion": 60},
                cost={"amount": 0.0004, "currency": "USD", "source": "pricing-table"},
            )
        with t.span("decision", name="route") as d:
            d.set(decision_type="route", chosen="bot", alternatives=["human"])
        t.set_output(answer="Your order ships tomorrow.")
    return str(t.trace_id)


def _failing_tool() -> str:
    """3. A tool raises -> Status.ERROR. RCA pinpoints the root cause."""
    try:
        with ar.record("support-agent.run", input={"q": "refund status?"}) as t:
            with t.span("retrieval", name="vector.search") as r:
                r.set(result_count=3)
            with t.span("llm", name="openai.chat") as llm:
                llm.set(model="gpt-4o", token_usage={"prompt": 290, "completion": 40})
            with t.span("tool", name="order_lookup"):
                raise RuntimeError("upstream 503 from fulfilment API")
    except RuntimeError:
        pass  # the SDK records the failure; it never suppresses the host error
    return str(t.trace_id)


def _empty_retrieval() -> str:
    """4. Retrieval returns nothing. RCA surfaces a finding (no failure)."""
    with ar.record("support-agent.run", input={"q": "what is your EIN?"}) as t:
        with t.span("retrieval", name="vector.search") as r:
            r.set(result_count=0)
        with t.span("llm", name="openai.chat") as llm:
            llm.set(model="gpt-4o", token_usage={"prompt": 120, "completion": 18})
        t.set_output(answer="I'm not sure about that.", confidence=0.21)
    return str(t.trace_id)


def _multi_agent() -> str:
    """5. Orchestrator with nested plan/search/synthesise children."""
    with ar.record("research-agent.run", input={"q": "compare A vs B"}) as t:
        with t.span("agent", name="orchestrator"):
            with t.span("llm", name="plan") as p:
                p.set(model="gpt-4o", token_usage={"prompt": 210, "completion": 95})
            with t.span("tool", name="web_search") as s:
                s.set(query="A vs B benchmarks", result_count=8)
            with t.span("llm", name="synthesize") as syn:
                syn.set(model="gpt-4o", token_usage={"prompt": 640, "completion": 220})
        t.set_output(answer="A wins on latency, B on cost.")
    return str(t.trace_id)


def _high_cost() -> str:
    """6. A large-context call. Totals roll-up shows the cost."""
    with ar.record("report-agent.run", input={"q": "summarise Q2 filings"}) as t:
        with t.span("retrieval", name="doc.fetch") as r:
            r.set(source="s3://filings", result_count=42)
        with t.span("llm", name="anthropic.messages") as llm:
            llm.set(
                provider="anthropic",
                model="claude-opus-4-8",
                token_usage={"prompt": 48000, "completion": 1800},
                cost={"amount": 0.74, "currency": "USD", "source": "pricing-table"},
            )
        t.set_output(answer="Revenue up 12% QoQ; margins flat.")
    return str(t.trace_id)


def _timeout() -> str:
    """7. A tool span that times out -> Status.TIMEOUT (explicit end())."""
    with ar.record("support-agent.run", input={"q": "track package"}) as t:
        with t.span("retrieval", name="kb.search") as r:
            r.set(result_count=1)
        with t.span("tool", name="carrier_api") as s:
            s.set(endpoint="https://carrier.example/track", timeout_ms=30000)
            s.end(ar.Status.TIMEOUT)
        t.set_output(answer="Carrier is slow; please retry shortly.")
    return str(t.trace_id)


def _handoff_decision() -> str:
    """8. A decision span that hands off bot -> human."""
    with ar.record("support-agent.run", input={"q": "cancel my account"}) as t:
        with t.span("llm", name="openai.chat") as llm:
            llm.set(model="gpt-4o", token_usage={"prompt": 150, "completion": 30})
        with t.span("decision", name="route") as d:
            d.set(
                decision_type="handoff",
                chosen="human",
                alternatives=["bot"],
                reason="account-closure requires a human agent",
            )
        t.set_output(answer="Connecting you to a specialist.")
    return str(t.trace_id)


def _long_pipeline() -> str:
    """9. An 8-step pipeline under a root agent. Deep replay step-through."""
    steps = [
        ("retrieval", "kb.search"),
        ("llm", "classify"),
        ("tool", "lookup_account"),
        ("retrieval", "policy.fetch"),
        ("llm", "draft_reply"),
        ("tool", "sentiment_check"),
        ("decision", "approve"),
        ("llm", "finalize"),
    ]
    with ar.record("workflow-agent.run", input={"q": "process ticket #4821"}) as t:
        with t.span("agent", name="pipeline"):
            for kind, name in steps:
                with t.span(kind, name=name) as s:
                    s.set(step=name)
        t.set_output(status="resolved", ticket="#4821")
    return str(t.trace_id)


def _context_snapshot() -> str:
    """10. A context snapshot (prompt/memory/policy/tools/env)."""
    snap = ar.snapshot(
        "support-agent.run",
        prompt=ar.PromptContext(
            system="You are a helpful support agent.",
            messages=(ar.PromptMessage(role="user", content="where is my order?"),),
            template="support.v1",
        ),
        memory_refs=[ar.MemoryRef("policy-faq", "v12")],
        policy=ar.PolicyRef("pii-guardrail", "2026-06"),
        tools=[
            ar.ToolSpec("order_lookup", version="1.0", description="look up an order"),
            ar.ToolSpec("web_search", version="2.1"),
        ],
        env={"model": "gpt-4o", "temperature": 0.2, "region": "us-east-1"},
    )
    return str(snap.snapshot_id)


def seed(path: str) -> dict[str, str]:
    ar.reset()
    ar.configure(path=path)
    manifest = {
        "clean_support_run": _clean_support_run(),
        "improved_candidate": _improved_candidate(),
        "failing_tool": _failing_tool(),
        "empty_retrieval": _empty_retrieval(),
        "multi_agent": _multi_agent(),
        "high_cost": _high_cost(),
        "timeout": _timeout(),
        "handoff_decision": _handoff_decision(),
        "long_pipeline": _long_pipeline(),
        "context_snapshot": _context_snapshot(),
    }
    manifest_path = Path(path) / "golden_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    ar.reset()
    return manifest


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else ".agent-recorder"
    manifest = seed(path)
    print(f"Seeded {len(manifest)} golden examples into {path!r}\n")
    width = max(len(label) for label in manifest)
    for label, ident in manifest.items():
        print(f"  {label.ljust(width)}  {ident}")
    print(f"\nManifest written to {Path(path) / 'golden_manifest.json'}")
    print("Try:  agent-recorder list   |   agent-recorder rca <failing_tool id>")


if __name__ == "__main__":
    main()
