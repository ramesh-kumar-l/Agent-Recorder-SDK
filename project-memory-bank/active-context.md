# Active Context

_The compressed "save state." Read this first on resume, after the numbered
memory-bank files. Update before ending any major feature._

_Last updated: 2026-06-21 — Phase 5 complete._

## Where we are
**Phase 5 — Root Cause Analysis: COMPLETE.** On top of Phases 1–4, the SDK now
explains *why* a recorded trace ended as it did: `RcaReport` (outcome, root
cause, decision path, findings) + `ar.rca(trace_id)`, `agent-recorder rca
<trace_id>` CLI. Replay-assisted (reuses the Phase 2 `ReplayEngine`); root cause
is the earliest failing span; findings come from a small, conservative,
deterministic rule library (span errors, timeouts, cancellations, empty
retrievals, recovered errors, missing output). No new persistence (computed
on-demand); byte-stable + exact codec round-trip. 120 tests green; ruff +
mypy(strict) clean. Repo releasable. See [[implementation-status]], ADR-0007.

Prior: **Phase 4 — Context Snapshot Engine: COMPLETE** (`Snapshot` +
`ar.snapshot`, `SnapshotStore` + `LocalSnapshotStore`, references-only
memory/policy, redaction before persistence). See ADR-0006.

## What exists now
- Working Python package at `sdk/agent_recorder/` (hexagonal/DDD, zero runtime deps).
- Phase 1 capture (record→redact→store→export) + Phase 2 replay
  (`application/replay/` + `domain/replay.py` + `serialization/replay_codec.py`)
  + Phase 3 diff (`application/diff/` + `domain/diff.py` +
  `serialization/diff_codec.py`) + Phase 4 snapshot (`application/snapshot/` +
  `domain/snapshot.py` + `serialization/snapshot_codec.py` +
  `ports/snapshot_store.py` + `adapters/storage/local_snapshot_store.py`)
  + Phase 5 RCA (`application/rca/` + `domain/rca.py` +
  `serialization/rca_codec.py`).
- Tooling: `pyproject.toml` (uv + hatchling), `.github/workflows/ci.yml`.
- Tests at `tests/{unit,property,integration,benchmark,golden}`.
- ADR-0001 (uv/hatchling, zero-dep), ADR-0002 (ULID), ADR-0003 (LocalJSONStore +
  inline default), ADR-0004 (replay determinism), ADR-0005 (diff alignment),
  ADR-0006 (context snapshot), ADR-0007 (root cause analysis).
  `architecture/phase-{1,2,3,4,5}-overview.md`. `examples/quickstart.py` +
  `replay_demo.py` + `diff_demo.py` + `snapshot_demo.py` + `rca_demo.py`.

## Decisions locked
- Stack: Python SDK (+ TS/React frontend at Phase 6). [[02-system-architecture]]
- SCP = external boundary behind stub ports. [[11-trust-boundaries]]
- Packaging uv+hatchling, **zero runtime deps**. ULID ids. Default store
  `LocalJSONStore` with **inline payloads** in Phase 1 (BlobStore exists, opt-in).
- Persistence is **synchronous** (once per trace, off the per-step hot path) —
  justified by the benchmark; async batching deferred to server-side ingest.

## What's next (NOT started — needs explicit approval per STOP CONDITION)
**Phase 6 — Visualization Platform.** Premium dark-first TS/React UI (8 screens:
Trace Explorer, Timeline, Replay, Context Inspector, Decision Graph, Diff, RCA,
Settings) over a thin HTTP API exposing the existing Python use cases; vitest +
Playwright. First step: design the read-only HTTP API surface over
record/replay/diff/snapshot/rca, then scaffold the frontend. Exit criteria in
[[implementation-status]]. See [[14-ui-design-system]] and [[02-system-architecture]].

## How to run
```
uv pip install -e ".[dev]"
uv run ruff check sdk tests && uv run mypy && uv run pytest
python examples/quickstart.py
```

## Open items / debt (small)
- `instrument()` is a logged no-op until vendor auto-instrumentation.
- Replay `live` mode is modeled (`ReplayMode.LIVE`) but guarded — raises
  `ReplayError` until agent-code + vendor-mock ports land (ADR-0004).
- Replay step snapshots are O(N²) memory for very large traces (tiny per entry);
  delta-encoding is the documented future lever (ADR-0004).
- Diff move detection is content-exact (move+modify shows as remove+add); field
  deltas treat lists as whole values; prompt *semantic* similarity (SCP Query
  port) deferred — literal structural diff only (ADR-0005).
- Blob offloading implemented + tested but not wired into the default record path.
- Benchmark gates: per-span capture < 50µs; replay < 200ms; diff < 500ms.
- Snapshot capture surfaces typed errors (explicit op, not the fail-safe hot
  path); memory/policy are references only; no snapshot latency gate (ADR-0006).
- RCA root cause is temporal (earliest failing span), not semantic causal
  inference; performance/cost anomaly rules deferred until a budget exists; no
  RCA latency gate — reuses the gated replay + a linear pass (ADR-0007).

See also: [[30-session-handoff]], [[26-active-initiatives]], [[03-current-state]].
