# 00 — Project Vision

## Tagline
> OpenTelemetry for AI Cognition

## What this is
Agent Recorder SDK is the **replayability, observability, traceability, explainability, and root-cause analysis layer for AI agents**. It is NOT another agent framework.

It makes every AI decision:
- Replayable
- Auditable
- Explainable
- Traceable
- Governable
- Trustworthy

## The one-sentence pitch
**Git History + OpenTelemetry + Flight Recorder + Replay Engine + Decision Timeline — for AI systems.**

## The question we answer
- SCP Memory answers: *"What does the system know?"*
- SCP Trust answers: *"How much should we believe it?"*
- **Agent Recorder answers: *"Why did the system do that?"***

## Core promise
Every AI execution becomes **recorded, searchable, explainable, replayable, diffable, and auditable — forever.**

## Boundaries (what we own vs. reuse)
Agent Recorder **owns**: execution traces, context snapshots, prompt lineage, tool traces, decision timelines, replay, diffing, root-cause analysis, execution observability, trace visualization.

Agent Recorder **never rebuilds** (lives in SCP): memory lifecycle, trust scoring, semantic retrieval, governance logic. See [[11-trust-boundaries]].

## Success criteria
Measured by trustworthiness, reliability, adoption, maintainability, architectural excellence, long-term ecosystem value. A solo developer must adopt it in **under 10 minutes**; an enterprise must trust it in production.

## Adoption bar
- Individual dev: `pip install` → wrap an agent → see a trace, in <10 min.
- Enterprise: encryption, PII redaction, retention, RBAC, compliance-ready.

See also: [[01-strategic-thesis]], [[02-system-architecture]], [[04-roadmap]].
