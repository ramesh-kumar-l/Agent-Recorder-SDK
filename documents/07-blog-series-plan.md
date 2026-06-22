# Blog Series Plan — "Building OpenTelemetry for AI Cognition"

The series is the primary **visibility engine**: each post is a self-contained
technical story that demonstrates Staff/Principal-level thinking and funnels
readers to the GitHub repo. Full drafts live in [`/blog_series`](../blog_series).

## Goals

- Show depth (architecture, trade-offs, determinism) → **hiring signal**.
- Drive **stars / first integrations** via a consistent end-of-post CTA.
- Build a reusable body of work (talks, README, interview stories all derive
  from these).

## The ten posts

| # | File | Title | Hook |
|---|------|-------|------|
| 1 | [`01-flagship-intro`](../blog_series/01-flagship-you-cant-debug-what-you-cant-replay.md) | You Can't Debug What You Can't Replay | The problem + thesis + hexagonal tour. The "read this first" post. |
| 2 | [`02-recording`](../blog_series/02-recording-immutable-traces.md) | Recording Agents Without Crashing Them | Immutable trace/span model, fail-safe capture, redact-before-persist. |
| 3 | [`03-replay`](../blog_series/03-deterministic-replay.md) | Deterministic Replay via Two Ports | Isolating non-determinism behind `Clock`/`IdGen`. |
| 4 | [`04-diff`](../blog_series/04-structural-diff.md) | Why ID-Based Diffing Fails for Agents | Structural alignment + 5-way classification. |
| 5 | [`05-snapshots`](../blog_series/05-context-snapshots-trust-boundaries.md) | Snapshots & the Trust Boundary | References, not content; the SCP line. |
| 6 | [`06-rca`](../blog_series/06-root-cause-analysis.md) | Explaining Agent Failures, Conservatively | Replay-assisted RCA, earliest-failing-span, no hallucinated causes. |
| 7 | [`07-zero-dep-api`](../blog_series/07-zero-dependency-http-api.md) | A Zero-Dependency HTTP API + React UI | Holding the no-deps line at the transport layer. |
| 8 | [`08-enterprise`](../blog_series/08-enterprise-rbac-encryption.md) | Enterprise Without Bloat | RBAC, encryption-at-rest, retention/erasure, compliance. |
| 9 | [`09-performance`](../blog_series/09-performance-and-otel.md) | Performance as a Test, OTel Without the SDK | Buffered writes, pooling, W3C/OTLP in ~100 lines. |
| 10 | [`10-multitenant`](../blog_series/10-multi-tenant-saas.md) | Multi-Tenant Isolation Without Touching Handlers | Thread-local routing, token buckets, Prometheus, Helm/k8s. |

## Publishing order & cadence

Publish **in order** — post 1 is the anchor every later post links back to.
Suggested cadence: **2 posts/week over 5 weeks** (sustains a feed presence without
burning the backlog). Each post:

1. Opens with a concrete failure scenario (uses the golden examples).
2. Shows real code from the repo + one mermaid diagram.
3. States the trade-off explicitly (what was rejected and why).
4. Ends with the same CTA: *"⭐ the repo, try `seed_golden.py`, tell me what
   breaks."*

## Distribution checklist (per post)

- Cross-post: Medium → Dev.to → personal site (canonical tag).
- Seed: relevant subreddits (r/MachineLearning, r/LocalLLaMA), Hacker News
  ("Show HN" only for post 1), LinkedIn, X.
- Link from the README and pin the flagship.
- Repurpose each post's diagram into a slide for the talk deck
  ([`09-talk-deck`](09-talk-deck.md)).

See: [`14-30-day-execution-plan`](14-30-day-execution-plan.md) for the sequenced
launch.
