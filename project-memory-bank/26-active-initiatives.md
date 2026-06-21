# 26 — Active Initiatives

_Last updated: 2026-06-21_

## In progress
- ✅ **Memory bank bootstrap** — 21 files. Complete.
- ✅ **Phase 1 — Execution Recording** — Complete. SDK records→redacts→stores→
  exports; CLI + example. See [[implementation-status]] and [[active-context]].
- ✅ **Phase 2 — Replay Engine** — Complete. Deterministic reconstructive replay:
  `ReplaySession` + `ar.replay`/`replay_cursor`, `agent-recorder replay` CLI,
  byte-stable harness, < 200ms gate. ADR-0004. See [[07-replay-model]].
- ✅ **Phase 3 — Diff Engine** — Complete. Deterministic trace diff: `TraceDiff`
  + `ar.diff`, `agent-recorder diff` CLI, structural alignment + content-hash
  moves, 5-way classification, golden regression harness, < 500ms gate. ADR-0005.
  See [[08-diff-model]].
- ✅ **Phase 4 — Context Snapshot Engine** — Complete. Immutable, redacted
  context snapshots: `Snapshot` (prompt/memory-ref/policy/tool-registry/env) +
  `ar.snapshot`/`get_snapshot`/`list_snapshots`, new `SnapshotStore` port +
  `LocalSnapshotStore`, `agent-recorder snapshots`/`snapshot` CLI. Memory/policy
  references only (trust boundary); redaction before persistence; byte-stable +
  exact round-trip. ADR-0006. See [[09-storage-model]] and [[11-trust-boundaries]].
- ✅ **Phase 5 — Root Cause Analysis** — Complete. Explain *why* a trace ended as
  it did: `RcaReport` (outcome/root-cause/decision-path/findings) + `ar.rca` +
  `agent-recorder rca` CLI. Replay-assisted (reuses `ReplayEngine`); root cause =
  earliest failing span; conservative deterministic finding rules; on-demand (no
  new persistence); byte-stable + exact round-trip. 120 tests green; ruff +
  mypy(strict) clean. ADR-0007. See [[05-domain-model]] and [[07-replay-model]].

- 🟡 **Phase 6 — Visualization Platform** — Built. Read-only HTTP API
  (`agent_recorder/server/`, pure stdlib `http.server`, zero new deps) over the
  existing use cases + dark-first TS/React UI (`frontend/`, 8 screens: Trace
  Explorer, Timeline, Replay, Context Inspector, Decision Graph, Diff, RCA,
  Settings). Web tier holds no business logic (engine + codec only). ruff +
  mypy(strict, 71 files) clean; full live HTTP round trip smoke-verified in
  plain Python. Open item: run `pytest` + frontend `vitest`/`Playwright` in a
  clean shell (sandbox pytest wedged mid-session). ADR-0008. See
  [[14-ui-design-system]] and [[02-system-architecture]].

## Next up (awaiting explicit approval — STOP CONDITION)
- ⏭️ **Phase 7 — Enterprise.** Not started. RBAC, multi-user, retention/erasure,
  Postgres/S3 adapters, encryption-at-rest, compliance/audit exports.

## Decisions locked
- Stack: **Python SDK + TypeScript/React frontend**.
- SCP: **external boundary behind stub ports/adapters**. See [[11-trust-boundaries]].
- Packaging **uv + hatchling**, zero runtime deps (ADR-0001); **ULID** ids
  (ADR-0002); default **LocalJSONStore** + inline payloads (ADR-0003).

## Risks being tracked
- Capture overhead (<5%): **validated** — per-span ≈ 7µs (0.7% of a 1ms step),
  gated in CI. See [[16-performance-targets]].
- Replay latency (<200ms): **validated** — 50-span reference trace, gated in CI.
- Diff latency (<500ms): **validated** — 50-span reference pair, gated in CI.
- Replay step snapshots are O(N²) memory for very large traces (delta-encoding is
  the documented future lever, ADR-0004).
- Diff move detection is content-exact and field deltas treat lists as whole
  values; semantic prompt diff (SCP Query) deferred (ADR-0005).
- Snapshot capture surfaces typed errors (explicit op, not the fail-safe hot
  path); memory/policy stored as references only; no snapshot latency gate (ADR-0006).
- RCA root cause is temporal (earliest failing span), not semantic causal
  inference; performance/cost anomaly rules deferred until a defined budget
  exists; no separate RCA latency gate (ADR-0007).
- Phase 6 HTTP API is localhost/dev-facing (CORS `*`, no auth); binding beyond
  localhost is out of scope until Phase 7 adds authentication (ADR-0008).
- Vendor auto-instrumentation fragility across openai/anthropic/langgraph churn
  (deferred; `instrument()` and replay `live` mode are guarded).
- Inline-payload default could bloat large traces — BlobStore offloading ready to
  switch on (ADR-0003).

See also: [[03-current-state]], [[04-roadmap]], [[30-session-handoff]].
