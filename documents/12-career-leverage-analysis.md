# Career Leverage Analysis — Agent Recorder SDK

How to convert this project into interview wins, a stronger resume/LinkedIn, and
tech-leadership credibility. Framed for **Staff / Principal** signal.

---

## What this project proves about you

| Signal interviewers look for | Evidence in this project |
|------------------------------|--------------------------|
| System design at scale | Hexagonal architecture, 9 phases, 115 files, multi-tenant ops |
| Trade-off ownership | 10 ADRs with explicit rejected alternatives |
| Engineering judgment | Zero-dep constraint, reference-only trust boundary, conservative RCA |
| Quality discipline | 293 tests, ruff + `mypy --strict`, CI performance gates |
| End-to-end delivery | Domain → adapters → CLI → HTTP API → React UI → Helm/k8s |
| Communication | Memory bank, ADRs, architecture docs, blog series |

## FAANG / big-tech interviews

- **System design round:** use this as your worked example. The prompt "design an
  observability system for AI agents" becomes a 45-minute walkthrough you've
  *actually built* — capture path, storage trade-offs, scaling (buffering,
  pooling, sampling), multi-tenant isolation, and the determinism insight.
- **Coding round:** the determinism harness and structural-diff alignment are
  rich, real algorithms you can discuss with total command.
- **"Tell me about a hard technical decision":** pick any ADR. The zero-dependency
  call (and what it cost) is a standout.

## Staff Engineer interviews

Staff is about **scope and multiplier**. Emphasize:
- Designing **constraints** (zero-dep, additive-only, <300-line files) that shaped
  a whole system and would shape a team's.
- The **reusable assets** ([`11`](11-reusable-asset-catalog.md)) — determinism
  harness, performance gates, ADR/memory-bank templates — i.e., patterns you'd
  bring to lift a whole org, not just ship a feature.
- The trust boundary with SCP: cross-system thinking, not just in-service design.

## Principal Engineer interviews

Principal is about **technical strategy and category-level thinking**:
- The thesis ([`01`](01-engineering-thesis.md)): identifying an *open category*
  (cognition observability) and aligning with an emerging standard (OTel GenAI).
- The roadmap ([`10`](10-future-roadmap.md)): a credible multi-year arc from SDK →
  standard/platform.
- Talking about **what you deliberately didn't build** (live replay, semantic
  diff) and why — restraint is a Principal signal.

## Resume bullets (drop-in, quantified)

- *Designed and shipped a zero-dependency Python SDK for AI-agent observability —
  record, deterministic replay, structural diff, and root-cause analysis —
  across 9 phases with 293 tests and CI-enforced performance gates.*
- *Architected a hexagonal/ports-&-adapters system isolating all non-determinism
  behind injected clock/id ports, enabling provable, property-tested replay.*
- *Built multi-tenant production operations: RBAC, encryption-at-rest, retention/
  erasure, per-principal rate limiting, Prometheus metrics, and a Helm/k8s
  deployment.*
- *Authored 10 ADRs and a 10-post technical blog series documenting trade-offs
  and driving open-source adoption.*

## LinkedIn

- **Headline idea:** "Building observability for AI agents · OpenTelemetry for AI
  Cognition · OSS."
- **Featured:** pin the flagship blog post + the repo.
- **Cadence:** one post per blog drop; share the diagram + the one-paragraph hook.
- **About section:** lead with the thesis sentence, link the case study.

## Conference talks & tech leadership

- The talk ([`09`](09-talk-deck.md)) positions you as a *speaker*, not just a
  builder — a durable Staff/Principal differentiator.
- The ADRs and memory bank are a portable demonstration of how you'd run technical
  decision-making and knowledge management for a team.
- Mentoring hook: the reusable catalog is literally "here's how I'd raise the bar"
  material.

## 60-second pitch (memorize this)

> "I built Agent Recorder — OpenTelemetry for AI cognition. Agents are
> non-deterministic, so I made replay provable by isolating all non-determinism
> behind two ports; then I added structural diff to catch behavioral regressions
> and replay-assisted RCA to explain failures. It's zero-dependency, nine phases,
> 293 tests, multi-tenant, and ships with Helm/k8s. The hardest call was holding
> the zero-dependency line — I own my serialization and OTLP export, and the
> payoff is that installing it can't break anyone's stack."

See: [`06-principal-engineer-case-study`](06-principal-engineer-case-study.md).
