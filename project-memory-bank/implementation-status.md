# Implementation Status

_Compressed save-state of what is built vs. pending, with per-phase exit
criteria. Update this before ending any major feature._

_Last updated: 2026-06-21 — Phase 5 complete (awaiting approval to start Phase 6)._

## Legend
✅ done · 🟡 in progress · ⏭️ not started (gated)

## Phase 1 — Execution Recording ✅
Capture complete execution traces to local storage with redaction and export.

**Built:**
- Pure domain: `Trace`, `Span`, value objects, ULID ids, schema version, errors
  (immutable, zero-dep). `sdk/agent_recorder/domain/`
- Ports: `Clock`, `IdGen`, `TraceStore`, `BlobStore`, `Serializer`, `Exporter`,
  `Redactor`, `ScpMemory/Trust/Query`. `sdk/agent_recorder/ports/`
- Serialization: domain↔JSON with ns-precise timestamps, deterministic
  canonical bytes (hash/diff-ready). `serialization/`
- Redaction (before persistence): field-name + value detectors (email, api_key,
  …), strategies drop/mask/hash/tokenize, audited `Redaction` records. `redaction/`
- Adapters: `SystemClock`, `UlidIdGen` (monotonic, thread-safe),
  `JsonSerializer`, `LocalJSONStore` (atomic writes), `LocalBlobStore`
  (content-addressed), `JsonExporter`, stub SCP adapters. `adapters/`
- Application: `Config` + `build_recorder` composition root, capture builders,
  `Recorder` (RecordExecution; sampling, totals roll-up, fail-safe finalize).
- Public API: `ar.record / record_fn / configure / get_trace / list_traces /
  export`; `instrument()` safe no-op (Phase 1+). CLI: `list / show / export`.
- Tests (56, all green): unit, property (hypothesis), integration, CLI,
  capture-overhead benchmark. Quality: `ruff` clean, `mypy --strict` clean.
- Docs: ADR-0001/0002/0003, `architecture/phase-1-overview.md`, README,
  `examples/quickstart.py`, CI workflow.

**Exit criteria — all met:**
- [x] Record a trivial agent run → JSON trace on disk.
- [x] Immutable, schema-versioned Trace/Span; exact JSON round-trip (property-tested).
- [x] PII redaction runs before persistence; redactions audited.
- [x] SDK never crashes host (store-failure test passes).
- [x] Capture overhead < 5% (per-span ≈ 7µs → 0.7% of a 1ms step; gated in CI).
- [x] CLI list/show/export; example + golden demo run.
- [x] ruff + mypy(strict) + full pytest green; repo releasable.

## Phase 2 — Replay Engine ✅
Deterministic reconstruction & playback of a recorded trace.

**Built:**
- Pure domain: `ReplaySession`, `ReplayStep`, `ReplayResult`, `ReplayMode`
  (immutable, frozen). `sdk/agent_recorder/domain/replay.py`
- Use case: `ReplayEngine` (`replay(trace_id, mode)` / `replay_trace`),
  deterministic timeline ordering, state-folding reducer, `ReplayCursor`
  step-through (`next/prev/goto/state`). `application/replay/`
- Serialization: `replay_codec` (session↔dict, exact round-trip).
- Wiring: `build_replay_engine` composition root; `ar.replay` / `ar.replay_cursor`
  public API; `agent-recorder replay` CLI.
- Tests (+19, 75 total green): unit, integration (record→replay), property-based
  determinism harness (byte-stable), latency benchmark. ruff + mypy(strict) clean.
- Docs: ADR-0004, `architecture/phase-2-overview.md`, `examples/replay_demo.py`.

**Exit criteria — all met:**
- [x] `ReplaySession` model + `replay(trace_id, mode)` API.
- [x] Reconstructive replay rebuilds the timeline from a stored trace.
- [x] Determinism harness: same trace + frozen Clock/IdGen → byte-identical session.
- [x] Replay < 200ms on a 50-span reference trace (gated benchmark).
- [x] `agent-recorder replay` CLI; example runs.
- [x] Replay never mutates the source trace (property-tested).
- Note: `live` re-execution modeled but guarded (needs agent code + vendor mocks).

## Phase 3 — Diff Engine ✅
Trace comparison & regression framework.

**Built:**
- Pure domain: `TraceDiff`, `SpanDiff`, `FieldDelta`, `DiffSummary`,
  `OutcomeDelta`, `ChangeKind` (immutable, frozen). `domain/diff.py`
- Use case: `DiffEngine` (`diff(left_id, right_id)` / `diff_traces`); structural
  alignment by `(parent_path, kind, name, ordinal)`, content-hash move detection,
  flattened field deltas, outcome delta. `application/diff/`
  (`signature`/`alignment`/`engine`).
- Serialization: `diff_codec` (diff↔dict, exact round-trip).
- Wiring: `build_diff_engine` composition root; `ar.diff` public API;
  `agent-recorder diff <left> <right>` CLI.
- Tests (+16, 91 total green): unit (5-way classification, field deltas, outcome,
  no-mutation, codec, missing-trace), integration (record→diff, facade),
  property-based determinism harness (byte-stable; `diff(a,a)` clean), latency
  benchmark, golden regression harness (committed baseline + drift detection).
- Docs: ADR-0005, `architecture/phase-3-overview.md`, `examples/diff_demo.py`.

**Exit criteria — all met:**
- [x] Span alignment by (parent_path, kind, name, ordinal) + content hash.
- [x] Classify each span unchanged/modified/added/removed/moved.
- [x] `TraceDiff` model + `diff(a, b)` API (and facade + CLI).
- [x] Diff < 500ms on a 50-span reference pair (gated benchmark).
- [x] Golden regression harness (baseline fixture; detects drift).
- [x] Deterministic, byte-stable; never mutates sources; ruff + mypy(strict) green.
- Note: prompt/text *semantic* similarity (SCP Query port) deferred; literal
  structural diff only — never reimplements retrieval.

## Phase 4 — Context Snapshot Engine ✅
Capture the agent's context state (*what the agent saw*) as immutable, redacted,
persisted snapshots.

**Built:**
- Pure domain: `Snapshot`, `SnapshotScope`, `PromptContext`, `PromptMessage`,
  `MemoryRef`, `PolicyRef`, `ToolSpec` (immutable, frozen). `domain/snapshot.py`
- New driven port: `SnapshotStore` + `LocalSnapshotStore` adapter (atomic JSON,
  one file per snapshot under `<root>/snapshots/`, ULID newest-first).
  `ports/snapshot_store.py`, `adapters/storage/local_snapshot_store.py`
- Use case: `SnapshotEngine` (`capture(scope, prompt/memory_refs/policy/tools/
  env/trace_id)`; redact-before-persist; memory/policy stored as references
  only). `application/snapshot/engine.py`
- Serialization: `snapshot_codec` (snapshot↔dict, exact round-trip).
- Wiring: `build_snapshot_engine` composition root; `ar.snapshot` /
  `ar.get_snapshot` / `ar.list_snapshots` public API; `agent-recorder snapshots`
  (list) + `agent-recorder snapshot <id>` (show) CLI.
- Tests (+14, 105 total green): unit (5-scope capture, populated_scopes,
  reference-only memory/policy, prompt+env PII redaction, codec round-trip,
  store list/delete, missing-get, no-mutation), integration (facade round-trip +
  redaction), property-based determinism harness (byte-stable + exact round-trip).
- Docs: ADR-0006, `architecture/phase-4-overview.md`, `examples/snapshot_demo.py`.

**Exit criteria — all met:**
- [x] `Snapshot` of prompt / memory-ref / policy / tool-registry / env.
- [x] `SnapshotStore` port + local adapter (atomic, newest-first).
- [x] `snapshot(scope)` API (and `get_snapshot`/`list_snapshots` + CLI).
- [x] PII redacted before persistence; redactions audited.
- [x] Memory & policy stored as references only (trust boundary honoured).
- [x] Deterministic, byte-stable, exact round-trip; ruff + mypy(strict) green.
- Note: snapshot capture surfaces typed errors (explicit op, not the fail-safe
  hot path); no latency gate in scope (ADR-0006).

## Phase 5 — Root Cause Analysis ✅
Explain *why* a recorded trace ended as it did (replay-assisted).

**Built:**
- Pure domain: `RcaReport`, `RootCause`, `DecisionStep`, `Finding`, `Severity`
  (immutable, frozen). `domain/rca.py`
- Use case: `RcaEngine` (`analyze(trace_id)` / `analyze_trace`) — loads a trace,
  reconstructs it via the Phase 2 `ReplayEngine` (replay-assisted), selects the
  earliest failing span as root cause, builds the decision path (failure
  flagged), runs the finding-rule library. `application/rca/engine.py`
- Anomaly/failure rule library (independent, pure, no invented thresholds):
  span errors, timeouts, cancellations, empty retrievals, recovered errors,
  missing output. `application/rca/findings.py`
- Serialization: `rca_codec` (report↔dict, exact round-trip).
- Wiring: `build_rca_engine` composition root; `ar.rca(trace_id)` public API;
  `agent-recorder rca <trace_id>` CLI.
- Tests (+15, 120 total green): unit (clean/failed outcomes, earliest-failure
  root cause, timeout/cancel/empty-retrieval/recovered/no-output findings,
  agent-critical, no-mutation, missing-trace, codec), integration (facade
  record→rca for failing & clean runs), property determinism harness (byte-stable
  + exact round-trip). ruff + mypy(strict) clean.
- Docs: ADR-0007, `architecture/phase-5-overview.md`, `examples/rca_demo.py`.

**Exit criteria — all met:**
- [x] Failure & decision-path explanation (`RcaReport` with `decision_path` +
      `root_cause`, failure step flagged).
- [x] Anomaly detection (conservative deterministic finding rules).
- [x] `RcaReport` model + `rca(trace_id)` API (and facade + CLI).
- [x] Replay-assisted debugging (reconstructs via `ReplayEngine`).
- [x] Deterministic, byte-stable, exact round-trip; never mutates source trace;
      ruff + mypy(strict) green.
- Note: root cause is temporal (earliest failing span), not semantic causal
  inference; performance/cost anomalies deferred until a budget exists (ADR-0007).

## Phase 6 — Visualization Platform ⏭️ (next, gated on approval)
**Exit (proposed):** TS/React dark-first UI; 8 screens (Trace Explorer, Timeline,
Replay, Context Inspector, Decision Graph, Diff, RCA, Settings); vitest +
Playwright; HTTP API over existing use cases.

## Phase 7 — Enterprise ⏭️
**Exit (proposed):** RBAC, multi-user, retention/erasure, Postgres/S3 adapters,
encryption-at-rest, compliance exports, audit controls.

## Standing guardrails
Additive only · no breaking changes · never rebuild SCP · STOP after each phase
for approval · every feature tested · every significant decision an ADR.
See [[11-trust-boundaries]], [[04-roadmap]], [[15-testing-strategy]].
