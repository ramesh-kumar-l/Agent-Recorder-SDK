---
title: "Snapshots and the Trust Boundary"
subtitle: "Capturing an agent's context by reference, not by copy"
tags: [ai-agents, architecture, privacy, system-design, python]
series: "Building Agent Recorder"
---

# Snapshots and the Trust Boundary

A trace tells you what an agent *did*. But to understand *why* it did it, you often
need to know the **context it was operating in**: the system prompt, the tools it
had available, the environment config, the memory it could draw on, the policy it
was bound by.

That's what a **snapshot** captures. And building it forced the most important
architectural decision in the whole project — not a clever algorithm, but a line I
refused to cross. This post is about that line: the **trust boundary**.

## What a snapshot holds

```python
snap = ar.snapshot(
    "support-agent.run",
    prompt=PromptContext(
        system="You are a helpful support agent.",
        messages=(PromptMessage(role="user", content="where is my order?"),),
        template="support.v1",
    ),
    memory_refs=[MemoryRef("policy-faq", "v12")],     # a reference
    policy=PolicyRef("pii-guardrail", "2026-06"),     # a reference
    tools=[ToolSpec("order_lookup", version="1.0")],
    env={"model": "gpt-4o", "temperature": 0.2},
)
```

Five facets: prompt, memory, policy, tools, environment. But look closely at
`memory_refs` and `policy`. They're not content. They're **references** — an id and
a version. That distinction is the entire post.

## The boundary: what we own vs. what we point at

Agent Recorder lives in an ecosystem. There's a separate system — the **Semantic
Control Plane (SCP)** — that *owns* memory, trust scoring, and governance. SCP
answers "what does the agent know?" and "how much should we trust it?" Agent
Recorder answers a different question: "why did the agent do that?"

The tempting mistake is to make the snapshot *complete* by copying SCP's memory and
policy content into it. After all, wouldn't a snapshot with the full memory be more
useful?

No. It would be a disaster:

```mermaid
flowchart TB
    subgraph SCP["Semantic Control Plane (owner)"]
        M["Memory content"]
        P["Policy content"]
    end
    subgraph AR["Agent Recorder (observer)"]
        S["Snapshot"]
    end
    S -->|"MemoryRef(id, version)"| M
    S -->|"PolicyRef(id, version)"| P
    S -. "❌ never copies content" .-> SCP
```

Copying content across the boundary creates three problems at once:

1. **Duplication.** Now memory lives in two systems and they drift. Which is true?
2. **Staleness.** A snapshot taken Monday embeds Monday's policy; the policy
   changes Tuesday; your "context" is now a lie.
3. **Leakage.** SCP's content might include sensitive or governed data that has no
   business being duplicated into an observability store with different retention
   and access rules.

So the rule (ADR-0006) is absolute: **store references, never content.** A
`MemoryRef("policy-faq", "v12")` says "the agent used version 12 of the policy-faq
memory." If you want to know what was *in* v12, you ask SCP — the system of record —
and you get the authoritative, current answer about that exact version.

## Enforce the boundary in the type system

Documentation doesn't enforce anything. The boundary holds because the *types* make
the wrong thing unrepresentable:

```python
@dataclass(frozen=True, slots=True)
class MemoryRef:
    memory_id: str
    version: str
    # there is simply nowhere to put content

@dataclass(frozen=True, slots=True)
class PolicyRef:
    policy_id: str
    version: str
```

There's no `content` field. You *can't* accidentally stuff a megabyte of memory into
a `MemoryRef`, because it has no slot for it. The boundary isn't a guideline a
future contributor might forget — it's baked into the shape of the data. This is one
of my favorite kinds of design: when the constraint you care about is structural,
you don't have to police it.

## What we *do* capture directly — redacted

Prompt, tools, and environment are Agent Recorder's own concern, so it captures them
in full — but through the same **redact-before-persist** pipeline from
[post 2](02-recording-immutable-traces.md). An email in the prompt is gone before
the snapshot hits disk, and the redaction is logged:

```python
ar.configure(redact=["email"])
snap = ar.snapshot("support-agent.run",
    prompt=PromptContext(messages=(PromptMessage("user", "email jane@acme.com"),)))

print(snap.prompt.messages[0].content)        # the email is masked
print([r.field_path for r in snap.redactions]) # ['prompt.messages.0.content']
```

So the snapshot is safe to store and share: the data you own is redacted, the data
someone else owns is referenced, and nothing sensitive is duplicated.

## A snapshot is just another immutable artifact

Like traces, snapshots are frozen, round-trip exactly through their codec, and live
behind a port (`SnapshotStore`) so the backend is swappable:

```python
loaded = ar.get_snapshot(str(snap.snapshot_id))
assert loaded == snap              # exact round-trip
print(snap.populated_scopes)       # [prompt, memory, policy, tools, env]
```

They show up in the CLI and the web UI alongside traces, giving you the "what was
the world like when this ran?" view next to the "what did it do?" view.

## Why this is a Staff/Principal-level decision

It's easy to read "store references, not content" as a small implementation detail.
It isn't. It's a statement about **system boundaries** — about understanding that
your component is one part of a larger whole and resisting the urge to absorb a
neighbor's responsibilities for short-term convenience.

The convenient choice (copy everything, be "self-contained") creates duplication,
staleness, and leakage that compound as the system grows. The disciplined choice
(reference, defer to the system of record) keeps each component honest and the
overall architecture legible. That kind of boundary-thinking — knowing what *not* to
build, and encoding it in your types — is exactly the judgment that distinguishes
senior design from merely competent design.

## Try it

```bash
python examples/snapshot_demo.py     # capture a snapshot with PII redaction
agent-recorder snapshots             # see it
```

---

*Part 5 of **Building Agent Recorder**. If "know what not to build" resonates, ⭐
the repo. Next: [explaining agent failures without letting an LLM
hallucinate the cause](06-root-cause-analysis.md).*
