# ADR Collection (Curated) — Agent Recorder SDK

The full Architecture Decision Records live in [`/adrs`](../adrs). This is a
leverage-framed digest: for each decision, the call made, what was rejected, why,
and the consequences. Ten ADRs span every phase — they are the single best
artifact for demonstrating Staff/Principal-level trade-off ownership.

> Format per ADR: **Decision · Alternatives rejected · Rationale · Consequences.**

---

### ADR-0001 — Packaging & Tooling
[`adrs/0001-packaging-and-tooling.md`](../adrs/0001-packaging-and-tooling.md)

- **Decision:** Pure-stdlib core, **zero runtime dependencies**; `uv` + hatchling;
  ruff + `mypy --strict` + pytest; Python ≥ 3.10.
- **Alternatives:** pydantic for models, FastAPI for the API, Poetry.
- **Rationale:** Adoption-first. Installing the SDK must never perturb a host
  agent's dependency tree. Heavy deps are the #1 reason an SDK gets rejected.
- **Consequences:** More hand-written serialization/validation; in exchange,
  frictionless install and a tiny supply-chain surface. Heavy features
  (crypto/Postgres/S3) become optional, lazy-imported extras.

### ADR-0002 — ULID Identifiers
[`adrs/0002-ulid-identifiers.md`](../adrs/0002-ulid-identifiers.md)

- **Decision:** ULID for all trace/span ids.
- **Alternatives:** UUIDv4, DB auto-increment, Snowflake.
- **Rationale:** Time-sortable (newest-first listing for free), collision-
  resistant, and **deterministic under a seeded generator** — essential for the
  replay/golden harness.
- **Consequences:** Custom encoder; lexicographic ordering doubles as chronology.

### ADR-0003 — Default Local Store
[`adrs/0003-default-local-store.md`](../adrs/0003-default-local-store.md)

- **Decision:** `LocalJSONStore`, one JSON file per trace, inline payloads.
- **Alternatives:** SQLite-first, async-first, single append log.
- **Rationale:** Zero-config and human-readable for Phase 1; atomic temp-file +
  `os.replace()` is crash-safe without a DB.
- **Consequences:** Not the scale answer (that's SQL/S3 + buffering later), but
  the perfect default for a 10-minute first run.

### ADR-0004 — Replay Determinism
[`adrs/0004-replay-determinism.md`](../adrs/0004-replay-determinism.md)

- **Decision:** **Reconstructive** replay only; determinism via injected
  `Clock`/`IdGen`. No live re-execution in Phase 2.
- **Alternatives:** Live replay (re-run the agent against recorded I/O).
- **Rationale:** Reconstructive replay is provably deterministic and side-effect
  free; live replay risks firing real tools/LLMs.
- **Consequences:** Replay shows the recorded timeline faithfully; "what-if"
  live replay is a deliberately deferred future capability.

### ADR-0005 — Diff Alignment
[`adrs/0005-diff-alignment.md`](../adrs/0005-diff-alignment.md)

- **Decision:** Align spans by structural key
  `(parent_path, kind, name, ordinal)` + content-hash move detection; 5-way
  classification (unchanged/modified/added/removed/moved).
- **Alternatives:** ID-based alignment, semantic/LLM diff.
- **Rationale:** Agent run ids and timestamps always differ, so ID diff is
  useless; semantic judgment belongs to SCP. Structural diff is deterministic,
  cheap, and explainable.
- **Consequences:** Robust behavioral regression detection; field-level deltas
  with token/cost/duration roll-ups.

### ADR-0006 — Context Snapshot
[`adrs/0006-context-snapshot.md`](../adrs/0006-context-snapshot.md)

- **Decision:** `Snapshot` domain + `SnapshotStore` port; capture
  prompt/tools/env directly, but **memory and policy as references only**;
  redact before persist.
- **Alternatives:** Copy full memory/policy content into the snapshot.
- **Rationale:** Trust boundary — SCP owns memory/governance content. Copying it
  duplicates data and leaks the boundary.
- **Consequences:** Snapshots are safe to store and share; they point at SCP
  entities rather than embedding them.

### ADR-0007 — Root Cause Analysis
[`adrs/0007-root-cause-analysis.md`](../adrs/0007-root-cause-analysis.md)

- **Decision:** Replay-assisted RCA; root cause = **earliest failing span**;
  a conservative, rule-based finding library.
- **Alternatives:** LLM-generated explanations, heuristic guessing.
- **Rationale:** Reuse the deterministic `ReplayEngine`; conservative rules are
  explainable and never hallucinate a cause.
- **Consequences:** Defensible, repeatable RCA reports; findings surface even when
  the run didn't outright fail (e.g. empty retrieval).

### ADR-0008 — Visualization HTTP API
[`adrs/0008-visualization-http-api.md`](../adrs/0008-visualization-http-api.md)

- **Decision:** Read-only API on stdlib `http.server`; React UI in a separate
  tree; CORS open in Phase 6 (RBAC added in Phase 7).
- **Alternatives:** FastAPI/uvicorn, server-rendered UI.
- **Rationale:** Hold the zero-dependency line even for the API; keep the UI
  build isolated from the Python package.
- **Consequences:** A tiny regex router and hand-rolled request handling; the
  payoff is no web-framework dependency in the SDK.

### ADR-0011 — Performance & Scale
[`adrs/0011-performance-scale.md`](../adrs/0011-performance-scale.md)

- **Decision:** `BufferedTraceStore` (async writes), `SimpleConnectionPool`,
  W3C TraceContext propagation, stdlib OTLP/JSON exporter.
- **Alternatives:** `opentelemetry-sdk` dependency, synchronous writes.
- **Rationale:** Non-blocking capture under load and OTel interop **without**
  importing a heavy SDK — propagation and OTLP are small enough to own.
- **Consequences:** ~100 lines of W3C/OTLP code to maintain; zero new deps and
  full control over the export path.

### ADR-0012 — Multi-Tenant SaaS
[`adrs/0012-multi-tenant-saas.md`](../adrs/0012-multi-tenant-saas.md)

- **Decision:** Thread-local `TenantRoutingStore`, token-bucket per-principal
  rate limiting, Prometheus `/metrics`, traceparent correlation via the audit
  detail dict; k8s + Helm.
- **Alternatives:** Query-level tenant scoping in every handler; `prometheus_client`.
- **Rationale:** Thread-local routing isolates tenants **without** touching any
  handler; metrics in Prometheus text format keep the zero-dep rule.
- **Consequences:** Filesystem-level tenant isolation
  (`{base}/tenants/{id}/`), additive `ApiContext` fields, production-ops surface.

---

**Reusable ADR template** extracted from this corpus →
[`11-reusable-asset-catalog`](11-reusable-asset-catalog.md).
