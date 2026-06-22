# Demo & Examples Pack — Agent Recorder SDK

The fastest path from "stranger on the repo" to "I get it" is **real data they can
poke at.** This pack documents the runnable demos and the ten golden examples,
plus three guided demo scenarios for talks and screen-recordings.

## One command to real data

```bash
python scripts/seed_golden.py          # → 10 examples in .agent-recorder/
agent-recorder list                    # see them
```

Full reference: [`examples/golden/README.md`](../examples/golden/README.md).

## The ten golden examples

| # | Label | Demonstrates | View with |
|---|-------|--------------|-----------|
| 1 | `clean_support_run` | Baseline run, token/cost totals | `show`, `replay` |
| 2 | `improved_candidate` | Diff target (cheaper model) | `diff` vs #1 |
| 3 | `failing_tool` | RCA root cause (`RuntimeError`) | `rca` |
| 4 | `empty_retrieval` | RCA finding without failure | `rca` |
| 5 | `multi_agent` | Nested orchestration tree | `replay` |
| 6 | `high_cost` | 48k-token roll-up | `show` |
| 7 | `timeout` | Non-error terminal status | `show` |
| 8 | `handoff_decision` | Decision-kind attributes | `show` |
| 9 | `long_pipeline` | 8-step deep replay | `replay` |
| 10 | `context_snapshot` | Snapshot (refs, not content) | `snapshots` |

These were verified end-to-end during authoring (CLI + HTTP API + `/metrics`).

## The five scripted demos

[`/examples`](../examples) ships runnable scripts:

- `quickstart.py` — record a multi-span run in ~10 lines.
- `replay_demo.py` — step through a recorded run.
- `diff_demo.py` — compare two runs.
- `snapshot_demo.py` — capture context with PII redaction.
- `rca_demo.py` — explain a failure.

## Demo scenario A — "The 3-minute wow" (for a talk or README GIF)

1. `python scripts/seed_golden.py` → 10 traces appear.
2. `agent-recorder rca <failing_tool>` → root cause = tool `order_lookup`
   (`RuntimeError`), failing step flagged in the decision path.
3. `agent-recorder diff <clean_support_run> <improved_candidate>` → `modified: 2`,
   `token_delta: -156`, `cost_delta: -0.0017` — "we made it cheaper, here's proof."
4. `agent-recorder-server` + open the React UI → same data, eight screens.

## Demo scenario B — "Regression caught" (for the diff blog post)

Record a baseline, change the prompt/model, record again, `diff`. Show that the
behavioral change is a **structural delta**, not a noisy text diff — the signal
that survives because alignment ignores volatile ids/timestamps.

## Demo scenario C — "Explainable failure" (for compliance/enterprise audience)

Run `failing_tool`, then `rca`. Show the decision path, the single flagged root
cause, and the findings list — a defensible, repeatable explanation with **no
LLM-generated guessing**. Pair with the audit log (`agent-recorder audit`).

## Customer-story framing (hypothetical, for narrative use)

- *"A support-agent team shipped a prompt change and CSAT dropped. With diff, they
  saw the routing decision had flipped from `human` to `bot` on edge cases —
  found in minutes, not a day of log spelunking."*
- *"A fintech needed to explain why an agent denied a request. RCA + audit gave
  them a reproducible, reference-able decision path for the regulator."*

> Mark hypothetical stories clearly as illustrative until real users supply
> testimonials.

See: [`07-blog-series-plan`](07-blog-series-plan.md),
[`Quick_Starter_Guide`](Quick_Starter_Guide.md).
