---
title: "Recording AI Agents Without Crashing Them"
subtitle: "Immutable traces, fail-safe capture, and redact-before-persist"
tags: [ai-agents, observability, python, data-modeling, privacy]
series: "Building Agent Recorder"
---

# Recording AI Agents Without Crashing Them

In [part 1](01-flagship-you-cant-debug-what-you-cant-replay.md) I argued that you
can't debug an agent you can't replay. But replay is only as good as the recording
underneath it. This post is about that recording layer — and the two rules that
shaped every line of it:

1. **The recorder must never change the agent's behavior.** Not its output, not its
   timing in any meaningful way, and *absolutely* not its exceptions.
2. **The most sensitive data in the stack — raw prompts, tool arguments, user
   inputs — must be redacted before it's ever written to disk.**

Get either of these wrong and the observability tool becomes a liability. Let's
build it so neither can happen.

## The domain: immutable by construction

A recorded run is a `Trace` — an aggregate of `Span`s. The first design decision:
both are **frozen dataclasses**. Once sealed, a trace can never be mutated.

```python
@dataclass(frozen=True, slots=True)
class Trace:
    trace_id: TraceId
    name: str
    started_at: int                       # epoch nanoseconds
    ended_at: int | None = None
    status: Status = Status.OK
    input: dict[str, Any] = field(default_factory=dict)
    output: dict[str, Any] = field(default_factory=dict)
    spans: tuple[Span, ...] = ()          # a tuple, not a list — immutable
    redactions: tuple[Redaction, ...] = ()
    totals: Totals = field(default_factory=Totals)
```

Why frozen? Because an audit record you can edit after the fact isn't an audit
record. Immutability also means a trace is safe to share across threads in the
analysis path with zero locking, and it makes the golden-test story trivial: a
trace either equals its baseline byte-for-byte, or it doesn't.

Each `Span` is a unit of work with a **kind** that drives its semantics:

```python
class SpanKind(str, Enum):
    LLM = "llm"; TOOL = "tool"; RETRIEVAL = "retrieval"
    DECISION = "decision"; MEMORY = "memory"; AGENT = "agent"; CUSTOM = "custom"
```

```mermaid
flowchart TD
    T["Trace: support-agent.run"]
    T --> S1["Span retrieval: kb.search"]
    T --> S2["Span llm: openai.chat"]
    T --> S3["Span decision: route"]
    S2 --> E1["Event: first_token"]
```

These kinds are the vocabulary the diff and RCA engines later reason over. A
`retrieval` that returns zero results means something; a `tool` that errors means
something else. Capturing *kind*, not just "a span," is what makes cognition
analyzable instead of just loggable.

## Capture: cheap on the hot path, frozen at the edges

There's a tension here. The domain is immutable, but *recording* is inherently
mutable — you open a span, attach attributes as you go, then close it. Building a
new frozen object on every `.set()` would be wasteful.

The resolution is a pair of mutable **builders** that exist only during capture and
freeze into immutable domain objects at the end:

```python
class ActiveSpan:
    def set(self, **attrs: Any) -> ActiveSpan:
        self.attributes.update(attrs)     # plain dict write — cheap
        return self

    def end(self, status: Status | None = None) -> Span:
        # freeze into an immutable Span exactly once
        return Span(span_id=self.span_id, kind=self.kind, name=self.name, ...)
```

On the hot path you're doing plain attribute writes — no copies, no validation
churn. The freeze happens once, on close. This is how capture stays under a
**50 µs/span** budget (a CI-enforced gate I cover in
[post 9](09-performance-and-otel.md)). For context, a single LLM call is hundreds
of milliseconds — so the recorder's overhead is a rounding error.

## The rule that matters most: never alter the host's exceptions

Here's the entire `__exit__` of a span builder:

```python
def __exit__(self, exc_type, exc, tb) -> Literal[False]:
    if exc is not None:
        self.set_error(exc)     # record that this span failed
    self.end()
    self._trace._pop(self)
    return False                # never suppress the host's exception
```

That `return False` is the most important line in the codebase. A context manager
that returns a truthy value from `__exit__` *swallows* the exception. We return
`False`, always. So this works exactly as you'd hope:

```python
try:
    with ar.record("agent.run") as t:
        with t.span("tool", name="flaky"):
            raise RuntimeError("upstream 503")
except RuntimeError:
    pass   # the SDK recorded the failure AND re-raised it to you
```

The span's status becomes `error`, its `error` field captures the type, message,
and stack — and your `except` block still fires. Observation without interference.
If the recorder itself hits a problem, capture degrades to a logged warning; it
never propagates a *recorder* error into your agent.

## Redact before you persist, not after

Most logging pipelines redact on read, or scrub logs after the fact. That's
backwards for agent data, where the payload *is* the sensitive part — the user's
message, the prompt, the tool arguments.

Agent Recorder redacts **on the wire, before anything touches storage**:

```mermaid
flowchart LR
    A["Captured span<br/>(raw attributes)"] --> B["Redactor"]
    B --> C["Redacted span"]
    B --> D["Redaction record<br/>(field_path, strategy, reason)"]
    C --> E["Store"]
    D --> E
```

And crucially, **each redaction is itself a recorded value object**:

```python
@dataclass(frozen=True, slots=True)
class Redaction:
    field_path: str                 # e.g. "input.email"
    strategy: RedactionStrategy     # DROP | MASK | HASH | TOKENIZE
    reason: str
```

So a trace doesn't just have the PII removed — it carries an auditable trail of
*what* was removed, *how*, and *why*. That's the difference between "we deleted
some stuff" and a compliance-ready record. The email never lands on disk, but you
can still prove the guardrail fired.

## Persistence: atomic, human-readable, zero-config

The default store writes one JSON file per trace under `.agent-recorder/traces/`.
Two deliberate choices:

- **One file per trace, plain JSON.** You can `cat` a trace and read it. No
  database to stand up, no schema migration to run. For a tool whose entire pitch
  is "adopt me in 10 minutes," the default has to be frictionless.
- **Atomic writes.** Write to a temp file, then `os.replace()`. You never get a
  half-written trace, even if the process dies mid-write.

```python
store = LocalJSONStore(".agent-recorder")
store.put(trace)                  # atomic
again = store.get(trace.trace_id) # round-trips exactly
```

When you outgrow local JSON, the `TraceStore` port has SQLite, Postgres, and
S3-backed implementations — same interface, swap one line of config. That's the
payoff of pushing storage behind a port: the recording logic never knows or cares.

## Putting it together

```python
import agent_recorder as ar
ar.configure(redact=["email"])    # redaction strategies, before recording

with ar.record("support-agent.run", input={"q": "email me at jane@acme.com"}) as t:
    with t.span("llm", name="openai.chat") as llm:
        llm.set(model="gpt-4o", token_usage={"prompt": 312, "completion": 84})
    t.set_output(answer="Done!")

stored = ar.get_trace(str(t.trace_id))
print(stored.totals.tokens.total)              # 396 — rolled up automatically
print([r.field_path for r in stored.redactions])  # the email was redacted, and logged
```

Token and cost totals roll up across spans for free. The email in the input is
gone from disk, but the redaction is on the record.

## Why this matters

The recording layer is unglamorous, but everything downstream — replay, diff, RCA —
inherits its guarantees. Because traces are **immutable**, replay is reproducible.
Because capture is **fail-safe**, teams trust it in production. Because redaction
happens **before persistence**, the most sensitive data never leaks. You can't bolt
those properties on later; they have to be true at the moment of capture.

Next up: the two-ports trick that turns these immutable traces into provably
deterministic replay.

---

*Part 2 of **Building Agent Recorder**. The SDK is zero-dependency and MIT-licensed
— ⭐ the repo, run `python scripts/seed_golden.py`, and read a real trace on disk.
Next: [Deterministic Replay via Two Ports](03-deterministic-replay.md).*
