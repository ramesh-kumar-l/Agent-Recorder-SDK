# Future Roadmap — Agent Recorder SDK

Phases 1–9 are complete (record → replay → diff → snapshot → RCA → visualization →
enterprise → performance → multi-tenant SaaS). This roadmap is **forward-looking**:
what compounds the work into adoption, credibility, and optionality.

> Two tracks run in parallel: **Product** (capabilities) and **Distribution**
> (reach). For a career/visibility goal, Distribution is weighted higher early.

## Next 3 months — "Make it findable and adoptable"

**Distribution (lead)**
- Publish the 10-post blog series (2/week); "Show HN" on the flagship.
- README refresh + badges + a 30-second demo GIF (see [`04`](04-open-source-readme.md)).
- First PyPI release (`pip install agent-recorder`); tag `v0.1.0`.
- `CONTRIBUTING.md`, `CHANGELOG.md`, issue/PR templates → "active project" signal.

**Product**
- Vendor auto-instrumentation: real `instrument("openai"/"anthropic")` patching
  (currently a logged no-op).
- One first-class framework integration (LangGraph **or** CrewAI) with an example.
- Wire blob offloading into the default record path for large payloads.

**Success metric:** first 100 GitHub stars; ≥ 3 external issues/PRs; 1 framework
integration demoed.

## Next 6 months — "Deepen the moat"

**Product**
- **Live ("what-if") replay** behind a guarded flag — re-execute a run with edited
  inputs/prompts against recorded or live tools. The deferred Phase-2 capability.
- **Semantic diff** layered on structural diff, using SCP as the judgment oracle
  (still no LLM guessing in the deterministic core).
- Emit W3C `tracestate` on `inject()` (multi-vendor baggage) and explicit OTel
  span links for richer graph fidelity.
- Hosted demo instance (the seeded UI) so people try before they install.

**Distribution**
- Submit the talk to PyData / a regional conf; record it.
- Comparison write-up vs LangSmith/Langfuse/Phoenix (honest, technical).

**Success metric:** live replay in beta; the talk delivered once; a recognizable
name in the "agent observability" conversation.

## Next 12 months — "Optionality: platform or standard"

**Product / platform**
- **Managed cloud** built on the Phase-9 multi-tenant core: hosted ingest,
  retention, RBAC, dashboards — OSS SDK as the wedge.
- Cross-trace analytics: cohort diffs, regression dashboards, alerting on
  behavioral drift.
- Contribute cognition-trace semantics back toward the **OpenTelemetry GenAI**
  conventions — aim to be a reference implementation, not a silo.

**Distribution / community**
- A second maintainer; a small contributor community.
- Case studies from real users (replace the hypothetical stories in
  [`08`](08-demo-and-examples-pack.md)).

**Success metric:** a paying design-partner *or* a meaningful upstream OTel
contribution — i.e. either the **startup** or the **standard** path is live.

## Decision gate at month 6

Choose the dominant path based on signal:

- Strong inbound from teams with budget → **startup** (managed cloud).
- Strong ecosystem/standards traction → **open-source/standard** leadership.
- Either way, the career signal is already banked by the shipped system + content.

See: [`13-startup-leverage-analysis`](13-startup-leverage-analysis.md),
[`14-30-day-execution-plan`](14-30-day-execution-plan.md).
