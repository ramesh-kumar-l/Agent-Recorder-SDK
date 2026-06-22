---
title: "Explaining Agent Failures, Conservatively"
subtitle: "Replay-assisted root-cause analysis that never hallucinates a cause"
tags: [ai-agents, debugging, observability, reliability, python]
series: "Building Agent Recorder"
---

# Explaining Agent Failures, Conservatively

We can now record an agent run, replay it deterministically, and diff two runs. The
payoff question is the one that started [this series](01-flagship-you-cant-debug-what-you-cant-replay.md):
**why did this run fail?**

There's an obvious, seductive answer in 2026: feed the trace to an LLM and ask it to
explain. I deliberately didn't do that — at least not in the core. This post is
about building **root-cause analysis (RCA)** that is replay-assisted, conservative,
and *defensible* — the kind of explanation you'd put in front of an SRE at 3am or a
regulator at any time.

## The bar: an explanation you can trust

An RCA tool that's confidently wrong is worse than no tool. If it points at the
wrong span, engineers chase ghosts. If it invents a plausible-sounding cause that
didn't happen, it actively misleads. So the design bar isn't "sound smart" — it's:

- **Repeatable** — same trace, same explanation, every time.
- **Grounded** — every claim traces to a fact in the recorded run.
- **Honest about uncertainty** — say "likely root cause," and never manufacture one.

That bar rules out a free-form LLM as the engine. It points instead at a small,
rule-based analyzer running on top of deterministic replay (ADR-0007).

## Step one: replay, then find the earliest failure

RCA reuses the replay engine from [post 3](03-deterministic-replay.md) — no new
reconstruction logic, just a consumer of the deterministic timeline. On that
timeline, the root-cause heuristic is deliberately simple and explainable:

> **The root cause is the earliest span whose status is `error`.**

```mermaid
flowchart LR
    S0["retrieval: vector.search<br/>ok"] --> S1["llm: openai.chat<br/>ok"]
    S1 --> S2["tool: order_lookup<br/>error ⬅ earliest failure"]
    S2 --> R["Root cause = order_lookup"]
```

Why earliest? Because in a sequential decision path, later failures are usually
*consequences* of the first one. The tool that 503'd is the cause; the empty
response the LLM then produced is a symptom. Walking the path in order and stopping
at the first failure is both intuitive and correct far more often than not — and
when it's wrong, the full decision path is right there for you to read.

```python
report = ar.rca(trace_id)
print(report.summary)
# "Trace 'support-agent.run' ended with status 'error';
#  likely root cause: tool 'order_lookup' (RuntimeError)."
```

Note the word **likely**. The system never claims certainty it doesn't have.

## Step two: the decision path

The report doesn't just hand you a culprit — it hands you the whole walk, with the
failure flagged:

```bash
$ agent-recorder rca <failing_tool_id>
```
```json
{
  "status": "error",
  "root_cause": { "kind": "tool", "name": "order_lookup", "summary": "tool 'order_lookup' (RuntimeError)" },
  "decision_path": [
    { "index": 0, "kind": "retrieval", "name": "vector.search", "status": "ok",    "is_failure": false },
    { "index": 1, "kind": "llm",       "name": "openai.chat",   "status": "ok",    "is_failure": false },
    { "index": 2, "kind": "tool",      "name": "order_lookup",  "status": "error", "is_failure": true }
  ]
}
```

This is the artifact I wanted that afternoon in part 1. The exact sequence of
decisions, in order, with the failing step marked. No re-running, no guessing —
because it's computed from the recorded, replayed trace.

## Step three: findings — even when nothing "failed"

Here's where conservative beats clever. Many agent problems aren't outright
exceptions. The run "succeeds" — status `ok` — but something was off: the retrieval
came back empty, the model burned an absurd number of tokens, a confidence score
cratered. A naive "did any span error?" check misses all of these.

So RCA also runs a library of **conservative finding rules** that surface
contributing factors independent of the terminal status:

```python
@dataclass(frozen=True, slots=True)
class Finding:
    code: str                 # "empty_retrieval", "span_error", ...
    severity: Severity        # INFO | WARNING | ERROR | CRITICAL
    summary: str
    span_id: SpanId | None
```

Run the `empty_retrieval` golden example, which ends with status `ok`:

```bash
$ agent-recorder rca <empty_retrieval_id>
```

There's no `root_cause` (nothing errored), but a **finding** flags that the
retrieval returned zero results — the likely reason the answer was weak. That's the
difference between "the run technically succeeded" and "here's why the user got a
bad answer." Each finding is a deterministic rule firing on a fact in the trace, not
an opinion.

```mermaid
flowchart TD
    T["Trace (replayed)"] --> RC["Root-cause: earliest error span"]
    T --> F["Finding rules<br/>(empty retrieval, high cost, ...)"]
    RC --> R["RcaReport"]
    F --> R
```

## Why conservative rules, not an LLM

Let me make the case directly, because it's a choice I'd defend in any design
review.

- **No hallucinated causes.** A rule either matches a fact or it doesn't. It cannot
  invent a tool that didn't fail or a retrieval that didn't happen. An LLM can, and
  under pressure to produce *an* answer, often will.
- **Determinism.** Same trace ⇒ same report. I property-test it
  (`test_rca_determinism.py`). You can't property-test a free-form LLM explanation.
- **Auditability.** Every finding has a `code` and points at a span. In a regulated
  setting, "rule `empty_retrieval` fired on span X" is defensible; "the AI thinks
  the problem was probably the retrieval" is not.
- **Cost and latency.** Rules are microseconds. No extra model call in your
  debugging hot path.

This isn't anti-LLM dogma. A natural-language *summary layer* on top of these
deterministic findings is genuinely useful, and it's on the roadmap. But the
**engine** — the thing that decides what the root cause *is* — must be conservative
and grounded. Put the LLM at the edge for phrasing, never at the core for judgment.

## The pattern: reuse, then constrain

Two design moves made this phase small and sturdy. First, **reuse**: RCA is a
consumer of the existing replay engine, not a parallel reconstruction path. One
source of truth for "what happened." Second, **constrain**: a deliberately humble
heuristic (earliest error) plus a library of explicit rules, rather than an
open-ended reasoner. The result is an RCA you can trust precisely because it doesn't
try to be smarter than the evidence.

## Try it

```bash
python scripts/seed_golden.py
agent-recorder rca <failing_tool_id>     # a clear root cause
agent-recorder rca <empty_retrieval_id>  # a finding, no failure
```

---

*Part 6 of **Building Agent Recorder**. If grounded-over-clever is your philosophy
too, ⭐ the repo. Next: [serving all of this through a web API and React UI with
zero dependencies](07-zero-dependency-http-api.md).*
