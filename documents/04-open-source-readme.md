# Open-Source README & Positioning

The live [`README.md`](../README.md) is solid (Phase 6 era). This document is the
**positioning rationale** plus a proposed README refresh that reflects all nine
phases and optimizes the first 30 seconds a stranger spends on the repo.

## Positioning

**Tagline:** *OpenTelemetry for AI Cognition.*

**One-liner:** Record, replay, diff, and explain why your AI agents do what they
do — with zero dependencies.

**Category:** AI agent observability / debuggability. Adjacent to LangSmith,
Langfuse, Arize Phoenix — **differentiated** on deterministic replay, structural
behavioral diff, and a zero-dependency, vendor-neutral core.

**The one sentence that should hook an engineer:**
> "You can't debug what you can't replay — so record the agent, replay the exact
> run, diff it against a good one, and get a defensible answer to *why*."

## Features (lead with these)

- 🎥 **Record** every agent run as an immutable, schema-versioned trace — fail-safe
  capture that never crashes your agent.
- ⏪ **Replay** any run deterministically, step by step.
- 🔬 **Diff** two runs structurally (not by ids) to see exactly what behavior
  changed across a prompt/model edit.
- 🩺 **Explain** failures with replay-assisted root-cause analysis.
- 📸 **Snapshot** the agent's context (prompt/tools/env; memory & policy by
  reference) with PII redacted before persistence.
- 📊 **Visualize** via a stdlib HTTP API + dark React UI; export to **OpenTelemetry**.
- 🏢 **Operate** at scale: RBAC, encryption-at-rest, retention/erasure, audit,
  multi-tenant isolation, rate limiting, Prometheus `/metrics`, Helm/k8s.
- 🪶 **Zero runtime dependencies.** Pure stdlib core. MIT.

## Quick start

```bash
uv venv && uv pip install -e ".[dev]"      # zero runtime deps
python scripts/seed_golden.py              # 10 ready-made examples
agent-recorder list
```

```python
import agent_recorder as ar

with ar.record("support-agent.run", input={"q": "where is my order?"}) as t:
    with t.span("retrieval", name="kb.search") as r:
        r.set(source="faq", result_count=2)
    with t.span("llm", name="openai.chat") as llm:
        llm.set(model="gpt-4o", token_usage={"prompt": 312, "completion": 84})
    t.set_output(answer="Ships tomorrow.")

print(ar.rca(str(t.trace_id)).summary)     # explain the run
```

## Examples that ship

`python scripts/seed_golden.py` seeds ten golden runs (clean, failing, diff pair,
multi-agent, timeout, snapshot, …) so a newcomer sees real data immediately. See
[`examples/golden/README.md`](../examples/golden/README.md) and
[`08-demo-and-examples-pack`](08-demo-and-examples-pack.md).

## Roadmap (README excerpt)

- ✅ Phases 1–9 complete: record → replay → diff → snapshot → RCA →
  visualization → enterprise → performance → multi-tenant SaaS.
- 🔜 Live "what-if" replay, semantic diff via SCP, managed cloud, vendor
  auto-instrumentation. See [`10-future-roadmap`](10-future-roadmap.md).

## README refresh checklist (to maximize first-impression conversion)

1. **Badges row:** build, `mypy --strict`, coverage/tests (293), license (MIT),
   Python ≥ 3.10, "zero deps".
2. **Hero line + 1 animated GIF/asciinema** of `seed_golden` → `rca` → UI.
3. **Move the 10-line quickstart above the fold**; collapse philosophy lower.
4. **"Why not just logs / LangSmith?"** comparison table (3 rows: replay,
   structural diff, zero-dep/self-host).
5. **Status line:** update "Phase 6" → "Phases 1–9 complete · 293 tests."
6. **Link the blog series** (visibility funnel) and the Quick Starter Guide.
7. **Add `CONTRIBUTING.md` + `CHANGELOG.md`** stubs to signal an active project.

See: [`07-blog-series-plan`](07-blog-series-plan.md),
[`Quick_Starter_Guide`](Quick_Starter_Guide.md).
