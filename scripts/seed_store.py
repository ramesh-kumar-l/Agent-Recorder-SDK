"""Seed a trace store with representative data for the UI / e2e tests.

Usage: ``python scripts/seed_store.py [path]`` (default ``.agent-recorder``).
Records a failing support-agent run (empty retrieval + failing tool), a clean
run, and one context snapshot — enough to exercise all eight screens.
"""

from __future__ import annotations

import sys

import agent_recorder as ar


def seed(path: str) -> None:
    ar.reset()
    ar.configure(path=path)
    try:
        with ar.record("support-agent.run", input={"q": "where is my order?"}) as bad:
            with bad.span("retrieval", name="vector.search") as r:
                r.set(result_count=0)
            with bad.span("tool", name="order_lookup"):
                raise RuntimeError("upstream 503")
    except RuntimeError:
        pass
    with ar.record("support-agent.run", input={"q": "hours?"}) as good:
        with good.span("llm", name="openai.chat") as llm:
            llm.set(token_usage={"prompt": 12, "completion": 8})
        good.set_output(answer="9-5, Mon-Fri")
    ar.snapshot("support-agent.run", env={"region": "us-east-1", "model": "gpt-4"})
    ar.reset()
    print(f"seeded {path}: traces={bad.trace_id}, {good.trace_id}")


if __name__ == "__main__":
    seed(sys.argv[1] if len(sys.argv) > 1 else ".agent-recorder")
