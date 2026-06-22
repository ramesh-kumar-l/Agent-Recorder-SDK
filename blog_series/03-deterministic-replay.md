---
title: "Deterministic Replay via Two Ports"
subtitle: "How isolating time and identity makes non-deterministic agents reproducible"
tags: [ai-agents, determinism, software-architecture, testing, python]
series: "Building Agent Recorder"
---

# Deterministic Replay via Two Ports

The whole premise of [this series](01-flagship-you-cant-debug-what-you-cant-replay.md)
is that you can't debug what you can't replay. So let's earn the word *replay* —
and specifically the word **deterministic**. If "replaying" a run gives you a
slightly different run each time, you've just reproduced the original problem.

This post is about the single architectural decision that makes replay provable:
**isolate all non-determinism behind two ports.**

## What "deterministic replay" must mean

A useful definition: *given the same recorded trace, replay produces a
byte-identical result every time.* Not "approximately the same timeline" —
identical. That's a strong claim, and it's only achievable if you can answer one
question: *where does non-determinism enter the system?*

For capture and reconstruction, there are exactly two sources:

```mermaid
flowchart TD
    A["Non-determinism in capture"] --> B["Time<br/>(when did this happen?)"]
    A --> C["Identity<br/>(what id does this get?)"]
    B --> D["Clock port"]
    C --> E["IdGen port"]
    D --> F["Deterministic core"]
    E --> F
```

(The model's token-level randomness and the outside world's flakiness are
non-determinism in *execution* — which is exactly why replay is *reconstructive*,
not re-execution. More on that below.)

Time and identity are the two things the core would otherwise pull from the
environment via `time.time()` and a random id generator. So we don't let it.

## The two ports

```python
class Clock(Protocol):
    def now_ns(self) -> int: ...

class IdGen(Protocol):
    def new_trace_id(self) -> TraceId: ...
    def new_span_id(self) -> SpanId: ...
```

Two tiny interfaces. In production, the adapters are the obvious ones:

```python
class SystemClock:
    def now_ns(self) -> int:
        return time.time_ns()

# UlidIdGen → time-sortable ULIDs from real entropy
```

In tests and replay, they're seeded:

```python
clock  = FrozenClock(start_ns=1_700_000_000_000_000_000, step_ns=1_000_000)
id_gen = SequenceIdGen(time_ms=1)   # deterministic, sequential ULIDs
```

The `FrozenClock` advances by a fixed step on each call; the `SequenceIdGen`
produces ids from a counter. Feed the *same* engine the *same* inputs with these
adapters, and every timestamp and id is predetermined. Nothing is left to chance.

## Why ULIDs, specifically

Identity is non-determinism, but it's also *information*. I chose
[ULIDs](https://github.com/ulid/spec) over UUIDv4 for ids precisely because they're
**time-sortable** and **seedable**:

- Sortable: listing traces newest-first is just a reverse sort of the filenames —
  no index, no `ORDER BY`. The id *is* the timestamp.
- Seedable: a ULID is a 48-bit millisecond timestamp plus 80 bits of randomness.
  Replace the randomness with a counter and you get deterministic ids that still
  sort correctly. That's the `SequenceIdGen`.

So the same property that makes replay deterministic (seedable ids) also gives you
free chronological ordering in production. One decision, two payoffs — documented in
ADR-0002.

## Reconstructive, not re-executed

Here's a design choice I want to defend explicitly, because it's tempting to get
greedy. There are two things "replay" could mean:

1. **Reconstructive replay** — rebuild the timeline from the stored spans and walk
   it step by step. No tools fire, no LLM is called.
2. **Live replay** — actually re-run the agent, feeding it the recorded inputs.

I shipped #1 and deliberately deferred #2 (ADR-0004). Why? Because live replay
*re-introduces* the non-determinism we're trying to escape — and worse, it fires
real side effects. Re-running an agent that calls `charge_customer()` or
`send_email()` during a debugging session is how you turn one incident into two.

Reconstructive replay is provably deterministic and side-effect free. It answers
"what happened, exactly?" — which is what you need 95% of the time. Live "what-if"
replay is a real future capability, but it belongs behind a guarded flag, not in
the default debugging loop.

## What replay gives you

The engine turns a trace into a `ReplaySession` — an ordered list of steps, each
carrying the state before and after that span:

```python
session = ar.replay(trace_id)              # deterministic ReplaySession
for step in session.steps:
    print(step.index, step.kind, step.name, step.status)
```

Or step through interactively with a cursor — the basis for the "scrubber" in the
web UI:

```python
cur = ar.replay_cursor(trace_id)
cur.next()        # advance one span
cur.state         # accumulated state at this point
cur.prev()        # step back
```

```mermaid
sequenceDiagram
    participant U as You
    participant C as ReplayCursor
    participant S as ReplaySession
    U->>C: next()
    C->>S: step[i]
    S-->>C: state_before, state_after
    C-->>U: current step + state
    U->>C: prev()
    C-->>U: previous step + state
```

Because the session is built from immutable spans through seeded ports, it's the
same every time — which is exactly what lets me write this test:

```python
def test_replay_is_deterministic(trace):
    a = engine.replay(trace.trace_id)
    b = engine.replay(trace.trace_id)
    assert a == b           # byte-identical, property-tested with hypothesis
```

That assertion is the whole point. Determinism isn't a hope or a "usually" — it's a
test that fails the build if it ever stops being true.

## The broader lesson: make the hard property structural

It would have been easy to treat determinism as a *testing concern* — sprinkle some
mocks, freeze time in the test harness, call it a day. The problem with that
approach is that the production code and the test code drift apart, and your "it's
deterministic" claim quietly stops being true.

Instead, determinism is **structural**. The production recorder and the test
recorder are the *same class* with different adapters injected. There is no special
"replay mode" branch in the engine. The thing I assert in tests is the literal thing
that runs in production, minus the entropy. When the property you care about most is
built into the dependency graph rather than bolted onto the tests, it can't rot.

This is the pattern I reach for now whenever a system needs reproducibility: find
the sources of non-determinism, name them, and put each behind a port. It's a small
amount of indirection that buys an enormous amount of confidence.

## Try it

```bash
python scripts/seed_golden.py
agent-recorder replay <long_pipeline_id>   # walk an 8-step run, step by step
```

The `long_pipeline` golden example is an eight-step workflow specifically so you can
feel the step-through.

---

*Part 3 of **Building Agent Recorder**. ⭐ the repo if provable determinism is your
kind of thing. Next, the algorithm I'm proudest of: [why ID-based diffing fails for
agents, and what to do instead](04-structural-diff.md).*
