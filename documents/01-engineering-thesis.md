# Engineering Thesis — Agent Recorder SDK

## Title

**OpenTelemetry for AI Cognition: a flight recorder and time machine for agents.**

## Vision

Every long-lived AI agent in production should be **recordable, replayable, and
explainable** — by default, with zero added dependencies, and without leaking the
most sensitive data in the stack. When an agent does something surprising, an
engineer should be able to *replay the exact run*, *diff it against a known-good
run*, and *get a defensible answer to "why."* Agent Recorder is the substrate
that makes that routine instead of heroic.

## Problem

AI systems are moving from stateless prompt→response calls to long-lived,
multi-step agents that retrieve, decide, call tools, and remember. That shift
breaks the debugging tools we have:

- **Non-determinism.** Re-running an agent rarely reproduces the failure. "Run it
  again and watch" is not a debugging strategy.
- **Opaque cognition.** Existing observability captures HTTP spans and token
  counts, not the *decision path* — which retrieval was empty, which tool failed,
  why the agent handed off to a human.
- **No regression signal.** Teams change a prompt or a model and have no
  structural way to see what *actually* changed in behavior across runs.
- **Compliance pressure.** Regulators increasingly demand auditable, explainable
  AI decisions, while the raw prompts and tool arguments are exactly the data you
  least want sprayed across logs.

You can't debug what you can't replay. Today, you can't replay.

## Why now

- **Agents are hitting production.** LangGraph, CrewAI, and bespoke orchestration
  are live; the operational pain is real and current.
- **A standard is forming.** OpenTelemetry's GenAI semantic conventions are
  stabilizing; aligning now (W3C TraceContext, OTLP export) rides that wave
  instead of fighting it.
- **The category is open.** Hosted tracing tools exist, but *deterministic
  replay* and *structural behavioral diff* of agent cognition are not solved as
  shared, vendor-neutral infrastructure.
- **Adoption friction is the moat-breaker.** A pure-stdlib, MIT, 10-minute SDK
  can spread where a heavyweight platform cannot.

## Differentiation

1. **Determinism as a design property, not a test mode.** All non-determinism is
   isolated behind `Clock` and `IdGen` ports. The same trace replays
   byte-identically — this is property-tested, not hoped for.
2. **Structural diff, not ID diff.** Spans align by
   `(parent_path, kind, name, ordinal)` with content-hash move detection, so two
   runs whose IDs and timestamps always differ can still be compared meaningfully.
3. **Reference-only trust boundary.** Agent Recorder never reimplements memory,
   trust, or governance (the Semantic Control Plane's job). It stores *references*
   to those entities — preventing duplication and keeping the boundary honest.
4. **Redact before persist.** PII/secrets are removed on the wire before storage,
   and each redaction is itself an auditable value object.
5. **Zero runtime dependencies.** Pure stdlib core; encryption, Postgres, S3 are
   optional extras that are lazy-imported and never required. Installing the SDK
   can't break a host's dependency tree.

## Long-term impact

- **For engineers:** "replay + diff + RCA" becomes the default agent debugging
  loop, the way stack traces and `git bisect` are defaults today.
- **For organizations:** an auditable, explainable record of agent decisions that
  satisfies compliance without a separate logging pipeline.
- **For the ecosystem:** a vendor-neutral cognition-trace format that bridges into
  OpenTelemetry, so agent behavior is observable in the tools teams already run.
- **As a platform:** the OSS SDK is the wedge; a managed replay/observability
  cloud (multi-tenant, already prototyped in Phase 9) is the natural extension.

See also: [`02-architecture-document`](02-architecture-document.md),
[`13-startup-leverage-analysis`](13-startup-leverage-analysis.md).
