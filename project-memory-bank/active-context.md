# Active Context

_The compressed "save state." Read this first on resume, after the numbered
memory-bank files. Update before ending any major feature._

_Last updated: 2026-06-22 — Phase 6 built (test runners pending clean shell)._

## Where we are
**Phase 6 — Visualization Platform: BUILT.** A read-only HTTP API (pure stdlib
`http.server`, zero new deps) + a dark-first TS/React UI (8 screens) sit over the
Phase 1–5 use cases. The web tier holds **no business logic**: each route calls
an existing engine and serializes with an existing codec. New
`agent_recorder/server/` (handlers/app/main) + `frontend/` (Vite + TS strict).
Console script `agent-recorder-server`. Verified this session: ruff clean, mypy
--strict clean (71 files incl. server), and the full live HTTP round trip via
standalone Python smoke (health/CORS/traces/rca/snapshots/404/400 + clean
shutdown). NOTE: `pytest` and `npm test`/`e2e` were not run to completion this
session — the sandbox pytest runner wedged mid-session (plain Python works);
re-run in a fresh shell. See [[implementation-status]], ADR-0008.

Prior: **Phase 5 — Root Cause Analysis: COMPLETE** (`RcaReport` + `ar.rca`,
replay-assisted, earliest-failing-span root cause, conservative finding rules;
120 tests green). See ADR-0007.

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

## What's next
1. **Verify Phase 6 in a clean shell** (the only open Phase 6 item): `uv run
   pytest` (full suite, incl. `tests/integration/test_server_api.py`); then
   `cd frontend && npm install && npm run typecheck && npm test && npm run e2e`
   (e2e needs `agent-recorder-server` on :8787 over a seeded store —
   `python scripts/seed_store.py .agent-recorder`).
2. **Phase 7 — Enterprise** (gated on approval, STOP CONDITION): RBAC,
   multi-user, retention/erasure, Postgres/S3 adapters, encryption-at-rest,
   compliance/audit exports. See [[04-roadmap]].

## How to run
```
uv pip install -e ".[dev]"
uv run ruff check sdk tests && uv run mypy && uv run pytest
python examples/quickstart.py
# Phase 6 visualization:
python scripts/seed_store.py .agent-recorder
agent-recorder-server --path .agent-recorder        # API on :8787
cd frontend && npm install && npm run dev            # UI on :5173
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
