# Active Context

_The compressed "save state." Read this first on resume, after the numbered
memory-bank files. Update before ending any major feature._

_Last updated: 2026-06-21 — Phase 4 complete._

## Where we are
**Phase 4 — Context Snapshot Engine: COMPLETE.** On top of Phases 1–3, the SDK
now captures the agent's context state as immutable, redacted snapshots:
`Snapshot` (prompt/memory-ref/policy/tool-registry/env) + `ar.snapshot` /
`ar.get_snapshot` / `ar.list_snapshots`, new `SnapshotStore` port +
`LocalSnapshotStore`, `agent-recorder snapshots`/`snapshot <id>` CLI. Memory and
policy are stored as references only (trust boundary); PII is redacted before
persistence; byte-stable determinism harness + exact codec round-trip. 105 tests
green; ruff + mypy(strict) clean. Repo releasable.
See [[implementation-status]], ADR-0006 and [[11-trust-boundaries]].

Prior: **Phase 3 — Diff Engine: COMPLETE** (`TraceDiff` + `ar.diff`,
`agent-recorder diff`, structural alignment + content-hash moves, < 500ms,
golden harness). See [[08-diff-model]].

## What exists now
- Working Python package at `sdk/agent_recorder/` (hexagonal/DDD, zero runtime deps).
- Phase 1 capture (record→redact→store→export) + Phase 2 replay
  (`application/replay/` + `domain/replay.py` + `serialization/replay_codec.py`)
  + Phase 3 diff (`application/diff/` + `domain/diff.py` +
  `serialization/diff_codec.py`) + Phase 4 snapshot (`application/snapshot/` +
  `domain/snapshot.py` + `serialization/snapshot_codec.py` +
  `ports/snapshot_store.py` + `adapters/storage/local_snapshot_store.py`).
- Tooling: `pyproject.toml` (uv + hatchling), `.github/workflows/ci.yml`.
- Tests at `tests/{unit,property,integration,benchmark,golden}`.
- ADR-0001 (uv/hatchling, zero-dep), ADR-0002 (ULID), ADR-0003 (LocalJSONStore +
  inline default), ADR-0004 (replay determinism), ADR-0005 (diff alignment),
  ADR-0006 (context snapshot). `architecture/phase-{1,2,3,4}-overview.md`.
  `examples/quickstart.py` + `replay_demo.py` + `diff_demo.py` + `snapshot_demo.py`.

## Decisions locked
- Stack: Python SDK (+ TS/React frontend at Phase 6). [[02-system-architecture]]
- SCP = external boundary behind stub ports. [[11-trust-boundaries]]
- Packaging uv+hatchling, **zero runtime deps**. ULID ids. Default store
  `LocalJSONStore` with **inline payloads** in Phase 1 (BlobStore exists, opt-in).
- Persistence is **synchronous** (once per trace, off the per-step hot path) —
  justified by the benchmark; async batching deferred to server-side ingest.

## What's next (NOT started — needs explicit approval per STOP CONDITION)
**Phase 5 — Root Cause Analysis.** Proposed first steps: `RcaReport` domain
(failure summary + decision path + contributing factors); `RcaEngine` over the
existing trace/replay/diff/snapshot artifacts; `rca(trace_id)` API + CLI; tests +
ADR-0007. Exit criteria in [[implementation-status]]. See [[05-domain-model]] and
[[07-replay-model]].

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

See also: [[30-session-handoff]], [[26-active-initiatives]], [[03-current-state]].
