"""Snapshot demo: capture the agent's context state, then read it back.

Run it::

    python examples/snapshot_demo.py

Or inspect captured snapshots from the CLI::

    agent-recorder snapshots
    agent-recorder snapshot <snapshot_id>
"""

from __future__ import annotations

import agent_recorder as ar
from agent_recorder.domain.snapshot import (
    MemoryRef,
    PolicyRef,
    PromptContext,
    PromptMessage,
    ToolSpec,
)


def main() -> None:
    # An email in the prompt is redacted before anything is persisted.
    ar.configure(redact=["email"])

    snap = ar.snapshot(
        "support-agent.run",
        prompt=PromptContext(
            system="You are a helpful support agent.",
            messages=(
                PromptMessage(role="user", content="email me at jane@acme.com"),
            ),
            template="support.v1",
        ),
        memory_refs=[MemoryRef("policy-faq", "v12")],   # reference only, not content
        policy=PolicyRef("pii-guardrail", "2026-06"),    # reference only
        tools=[
            ToolSpec("order_lookup", version="1.0", description="look up an order"),
            ToolSpec("web_search", version="2.1"),
        ],
        env={"model": "gpt-4o", "temperature": 0.2, "sdk": "agent-recorder/0.1.0"},
    )

    print(f"snapshot_id = {snap.snapshot_id}")
    print(f"scope       = {snap.scope}")
    print(f"populated   = {[s.value for s in snap.populated_scopes]}\n")

    loaded = ar.get_snapshot(str(snap.snapshot_id))
    assert loaded == snap  # round-trips exactly from the store

    print(f"prompt.user = {snap.prompt.messages[0].content!r}  (PII redacted)")
    print(f"memory_refs = {[(m.memory_id, m.version) for m in snap.memory_refs]}")
    print(f"tools       = {[t.name for t in snap.tools]}")
    print(f"env         = {snap.env}")
    print(f"redactions  = {[r.field_path for r in snap.redactions]}")


if __name__ == "__main__":
    main()
