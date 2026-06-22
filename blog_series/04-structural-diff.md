---
title: "Why ID-Based Diffing Fails for AI Agents"
subtitle: "Structural span alignment, content-hash moves, and a 5-way change classification"
tags: [ai-agents, algorithms, diffing, observability, python]
series: "Building Agent Recorder"
---

# Why ID-Based Diffing Fails for AI Agents

You change a prompt. You swap `gpt-4o` for `gpt-4o-mini`. You tweak a retrieval
threshold. Now the question every team actually has: **what did that change about
how my agent behaves?**

This is a diff problem, and it sounds easy. It is not. This post is about the
algorithm that took me the longest to get right, and the realization that unlocked
it: for AI agents, **you cannot diff by id.**

## The trap: ids and timestamps are noise

Here's the naive approach. Two runs, each a list of spans, each span with an id.
Match spans by id, compare the matches. Clean, obvious, and completely useless —
because **every id is different between runs.** Trace ids differ. Span ids differ.
Timestamps differ down to the nanosecond. Run the *exact same agent on the exact
same input twice* and not a single id will match.

```mermaid
flowchart LR
    subgraph Run A
        A1["span 01H8...A1<br/>llm: openai.chat"]
    end
    subgraph Run B
        B1["span 01H9...ZZ<br/>llm: openai.chat"]
    end
    A1 -. "ids differ —<br/>no match!" .-> B1
```

If you align by id, every span shows up as "removed from A, added to B." A 100%
churn diff that tells you nothing. The ids and timestamps are exactly the fields you
must **ignore**.

## The insight: align by structural position

What's *stable* between two runs of the same agent isn't the id — it's the span's
**position in the cognition tree** and its **semantic role**. A retrieval named
`kb.search` under the orchestrator is "the same span" across runs, even though its
id and timing differ, because it occupies the same structural slot.

So I align by a composite **structural key**:

```
(parent_path, kind, name, ordinal)
```

- **parent_path** — where it sits in the tree (its ancestry by name/kind).
- **kind** — `llm`, `tool`, `retrieval`, `decision`…
- **name** — `kb.search`, `openai.chat`…
- **ordinal** — the Nth sibling with that signature, so repeated identical calls
  still line up 1-to-1.

```mermaid
flowchart TB
    subgraph Keying
        K["key = (parent_path, kind, name, ordinal)"]
    end
    A1["A: llm openai.chat #0"] --> K
    B1["B: llm openai.chat #0"] --> K
    K --> M["Aligned: same structural slot"]
```

Two spans with the same structural key are "the same span," full stop — regardless
of id or timestamp. This is ADR-0005, and it's the difference between a diff that's
all noise and one that's all signal.

## Five kinds of change

Once spans are aligned, every span falls into one of five buckets:

| Change | Meaning |
|--------|---------|
| **unchanged** | aligned, and all compared fields equal |
| **modified** | aligned, but some fields differ (model, tokens, params…) |
| **added** | present in the candidate, absent in the baseline |
| **removed** | present in the baseline, absent in the candidate |
| **moved** | same *content*, different structural position |

That last one — **moved** — is why id-diffing's cousin, naive structural diffing,
also isn't enough. If the agent did the same tool call but earlier in the sequence,
that's not "removed here, added there" — it's a *move*, and saying so is more
honest. I detect moves with a content hash: a span whose structural slot changed but
whose content hash matches an unaligned span elsewhere is a move, not a delete +
insert.

## What a real diff looks like

Here are two of the golden examples — a clean run and a "cheaper model" candidate:

```bash
$ agent-recorder diff <clean_run> <improved_candidate>
```
```json
{
  "summary": { "unchanged": 1, "modified": 2, "added": 0, "removed": 0, "moved": 0 },
  "outcome_delta": { "token_delta": -156, "cost_delta": -0.0017, "duration_delta_ms": -0.046 },
  "span_diffs": [
    { "change": "unchanged", "kind": "decision", "name": "route" },
    { "change": "modified", "kind": "llm", "name": "openai.chat",
      "field_deltas": [
        { "path": "attributes.model", "left": "gpt-4o", "right": "gpt-4o-mini" },
        { "path": "attributes.cost.amount", "left": 0.0021, "right": 0.0004 }
      ] }
  ]
}
```

Read that top-down. The routing decision is **unchanged** — good, the cheaper model
didn't break the agent's behavior. Two spans are **modified** — and the field-level
deltas show *exactly* what: the model name and the cost. The outcome rolled up to
**156 fewer tokens** and a real cost reduction. That's a prompt/model change you can
ship with evidence, not vibes.

And notice what's *not* there: no noise about ids, no spurious add/removes. Every
line is a real behavioral difference.

## Why not semantic diffing?

The obvious "smarter" idea is to ask an LLM whether two runs are *meaningfully*
different — semantic diff. I deliberately didn't build that into the core, for two
reasons.

First, **determinism**. Structural diff is a pure function: same inputs, same diff,
every time. I property-test exactly that. An LLM-based diff is non-deterministic —
ironic for a tool whose whole job is taming non-determinism.

Second, **boundaries**. Semantic judgment ("is this answer *better*?") is a
different system's job — in this architecture, the Semantic Control Plane's. The
diff engine's job is to tell you *what changed*, structurally and exactly. Layering a
semantic view on top of a deterministic structural base is fine (it's on the
roadmap); making the base itself non-deterministic is not.

## The cost of getting alignment right

I'll be honest: the structural key took several iterations. Early versions forgot
the `ordinal`, so two identical sibling tool calls collapsed into one and the diff
lied. An earlier version keyed on a path that included volatile data, and moves
showed up as modifications. The lesson that stuck:

> A diff is only as trustworthy as its alignment. If the matching is wrong, every
> downstream "change" is a fabrication.

Getting the key down to `(parent_path, kind, name, ordinal)` — and nothing volatile
— is what makes the output something you'd actually base a release decision on.
It's deterministic, it's cheap (a single pass plus field comparison, well under the
500 ms gate for 50-span traces), and it's explainable, because you can always point
at *why* two spans were considered the same.

## Try it

```bash
python scripts/seed_golden.py
agent-recorder diff <clean_support_run> <improved_candidate>
```

Then edit one of the golden examples — change a model, add a span — re-seed, and
diff again. Watch the classification shift between modified / added / moved.

---

*Part 4 of **Building Agent Recorder**. If structural alignment scratches an itch,
⭐ the repo. Next: [snapshots and the trust boundary — why I store references, not
content](05-context-snapshots-trust-boundaries.md).*
