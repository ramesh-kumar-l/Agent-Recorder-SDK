---
title: "You Can't Debug What You Can't Replay: Building OpenTelemetry for AI Cognition"
subtitle: "Why AI agents broke my debugger, and the flight recorder I built to fix it"
tags: [ai-agents, observability, llm, software-architecture, python]
series: "Building Agent Recorder"
canonical_url: ""
---

# You Can't Debug What You Can't Replay

A support agent in production told a customer their order had shipped. It hadn't.
By the time anyone looked, the run was gone — no way to see which retrieval came
back empty, which tool returned stale data, or why the model decided to answer
instead of handing off to a human.

So I did what we always do: I re-ran it. It worked fine. I re-ran it again. Still
fine. The bug was real, the customer was real, and my debugger had nothing to say.

That afternoon I wrote down the sentence that became this whole project:

> **You can't debug what you can't replay.**

This is the first post in a series about **Agent Recorder** — an open-source,
zero-dependency Python SDK I built to record, replay, diff, and explain what AI
agents actually do. Think *OpenTelemetry, but for cognition instead of HTTP
spans.* This post is the why and the shape of the thing; the rest of the series
goes deep on each piece.

## Why agents break our tools

We spent twenty years building great tools for **deterministic** software. Stack
traces, breakpoints, `git bisect`, structured logs — they all assume that if you
run the same code with the same input, you get the same behavior.

LLM agents violate that assumption on three axes at once:

```mermaid
flowchart LR
    A["Same input"] --> B{"Agent run"}
    B -->|temperature, sampling| C["Different tokens"]
    B -->|tool latency, retries| D["Different timing"]
    B -->|retrieval, memory| E["Different context"]
    C --> F["Different behavior"]
    D --> F
    E --> F
```

1. **The model is non-deterministic.** Same prompt, different completion.
2. **The world is non-deterministic.** Tools time out, APIs return different data,
   retrieval ranks shift.
3. **The agent is stateful.** It remembers, plans, and routes — so a tiny upstream
   difference cascades.

"Run it again and watch" is not a debugging strategy when running it again
produces a *different run.* And the logs most teams have show the HTTP calls, not
the **decision path** — not *which* retrieval was empty or *why* the agent picked
the tool that failed.

## What I actually needed

I wanted four verbs:

- **Record** — capture every run as a durable, structured artifact, without
  slowing the agent down or crashing it.
- **Replay** — reconstruct any past run *deterministically*, step by step.
- **Diff** — compare two runs and see exactly what behavior changed when I edited a
  prompt or swapped a model.
- **Explain** — get a defensible answer to "why did this fail?"

And two constraints I refused to compromise on:

- **Zero runtime dependencies.** An observability SDK that drags in pydantic,
  FastAPI, and a database driver will get rejected at the door. Mine had to be pure
  standard library, so installing it can never break someone's dependency tree.
- **Fail-safe by construction.** The recorder must never alter the agent's
  behavior — no swallowed exceptions, no changed control flow.

## The one idea that makes it work

Here's the insight the whole system rests on:

> **Make all non-determinism a port.**

In hexagonal architecture, a *port* is an interface for something the core
shouldn't know the details of. Time and identity are the two sources of
non-determinism in capture, so I put both behind ports:

```python
class Clock(Protocol):
    def now_ns(self) -> int: ...

class IdGen(Protocol):
    def new_trace_id(self) -> TraceId: ...
    def new_span_id(self) -> SpanId: ...
```

In production, the adapters are `SystemClock` and a ULID generator. In tests — and
in replay — they're a `FrozenClock` and a `SequenceIdGen`. The *same* engines run
both ways. That single decision is what makes replay **provable** rather than
hopeful: feed a recorded trace through the engine with seeded time and ids, and you
get a byte-identical result. I assert exactly that with property-based tests.

## The shape of the system

Everything hangs off an immutable domain at the center, with side effects pushed to
the edges behind ports:

```mermaid
flowchart TB
    subgraph In["You call this"]
        REC["ar.record(...)"]
    end
    subgraph Core["Pure core"]
        DOM["Trace / Span (immutable)"]
        ENG["Recorder · Replay · Diff · RCA"]
    end
    subgraph Ports["Ports"]
        CK["Clock"]; IG["IdGen"]; ST["TraceStore"]; RD["Redactor"]
    end
    subgraph Out["Swappable adapters"]
        LJS["LocalJSONStore"]; SQL["SQLite/Postgres"]; OT["OTLP export"]
    end
    In --> ENG --> DOM
    ENG --> Ports --> Out
```

The public surface is deliberately tiny. Recording a run looks like this:

```python
import agent_recorder as ar

with ar.record("support-agent.run", input={"q": "where is my order?"}) as t:
    with t.span("retrieval", name="kb.search") as r:
        r.set(source="faq", result_count=0)          # uh oh — nothing found
    with t.span("llm", name="openai.chat") as llm:
        llm.set(model="gpt-4o", token_usage={"prompt": 312, "completion": 84})
    with t.span("tool", name="order_lookup"):
        raise RuntimeError("upstream 503 from fulfilment API")
```

That's the whole authoring API: a `record` context manager, nested `span` context
managers, and `.set(...)` for attributes. The spans nest automatically. If a block
raises, the SDK records the failure and **re-raises** — your agent's behavior is
untouched.

## What you get back

Once it's recorded, the four verbs light up. Here's the one that would have saved
me that afternoon — root-cause analysis:

```bash
$ agent-recorder rca <trace_id>
```
```json
{
  "status": "error",
  "summary": "Trace 'support-agent.run' ended with status 'error'; likely root cause: tool 'order_lookup' (RuntimeError).",
  "root_cause": { "kind": "tool", "name": "order_lookup", "summary": "tool 'order_lookup' (RuntimeError)" },
  "decision_path": [
    { "index": 0, "kind": "retrieval", "name": "vector.search", "is_failure": false },
    { "index": 1, "kind": "llm", "name": "openai.chat", "is_failure": false },
    { "index": 2, "kind": "tool", "name": "order_lookup", "is_failure": true }
  ]
}
```

No re-running. No guessing. The exact decision path, the failing step flagged, and a
conservative, repeatable explanation — generated by replaying the recorded trace,
not by asking an LLM to speculate.

And when I change a prompt and want to know what *actually* changed in behavior, I
diff two runs:

```bash
$ agent-recorder diff <baseline_id> <candidate_id>
```
```json
{ "summary": { "unchanged": 1, "modified": 2, "added": 0, "removed": 0 },
  "outcome_delta": { "token_delta": -156, "cost_delta": -0.0017 } }
```

Two spans changed, the run got 156 tokens cheaper, and I can see precisely which
fields differed. That's a structural diff that survives the fact that every id and
timestamp is different between runs — a problem that turns out to be surprisingly
deep, and the subject of [post 4](04-structural-diff.md).

## What this series covers

Over the next nine posts I'll go deep on each phase of the build:

1. **This post** — the why and the shape.
2. **Recording** — immutable traces and fail-safe capture.
3. **Deterministic replay** — the two-ports trick, in full.
4. **Structural diff** — why ID-based diffing fails for agents.
5. **Snapshots & trust boundaries** — storing references, not content.
6. **Root-cause analysis** — explaining failures without hallucinating.
7. **A zero-dependency HTTP API + React UI.**
8. **Enterprise without bloat** — RBAC, encryption, retention.
9. **Performance as a test, OpenTelemetry without the SDK.**
10. **Multi-tenant isolation** — without touching a single handler.

It's nine phases, 293 tests, `mypy --strict` clean, and zero runtime dependencies.

## Try it in 30 seconds

```bash
git clone <repo> && cd Agent-Recorder-SDK
uv venv && uv pip install -e ".[dev]"
python scripts/seed_golden.py     # 10 ready-made example runs
agent-recorder rca <a-failing-id> # see the magic
```

---

*This is part 1 of **Building Agent Recorder**. If "record → replay → diff →
explain" sounds like something your agents need, ⭐ the repo, run
`scripts/seed_golden.py`, and tell me what breaks. Next up: [how to record an
agent without ever crashing it](02-recording-immutable-traces.md).*
