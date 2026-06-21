# Active Context

_The compressed "save state." Read this first on resume, after the numbered
memory-bank files. Update before ending any major feature._

_Last updated: 2026-06-21 — Phase 3 complete._

## Where we are
**Phase 3 — Diff Engine: COMPLETE.** On top of Phases 1–2, the SDK now
deterministically diffs two stored traces: `TraceDiff` + `ar.diff`,
`agent-recorder diff <left> <right>` CLI, structural span alignment with
content-hash move detection, 5-way classification, field/outcome deltas,
byte-stable determinism harness, < 500ms latency gate, and a golden regression
harness. 91 tests green; ruff + mypy(strict) clean. Repo releasable.
See [[implementation-status]] and [[08-diff-model]].

Prior: **Phase 2 — Replay Engine: COMPLETE** (`ReplaySession` + `ar.replay` /
`ar.replay_cursor`, `agent-recorder replay`, < 200ms). See [[07-replay-model]].

## What exists now
- Working Python package at `sdk/agent_recorder/` (hexagonal/DDD, zero runtime deps).
- Phase 1 capture (record→redact→store→export) + Phase 2 replay
  (`application/replay/` + `domain/replay.py` + `serialization/replay_codec.py`)
  + Phase 3 diff (`application/diff/` + `domain/diff.py` +
  `serialization/diff_codec.py`).
- Tooling: `pyproject.toml` (uv + hatchling), `.github/workflows/ci.yml`.
- Tests at `tests/{unit,property,integration,benchmark,golden}`.
- ADR-0001 (uv/hatchling, zero-dep), ADR-0002 (ULID), ADR-0003 (LocalJSONStore +
  inline default), ADR-0004 (replay determinism), ADR-0005 (diff alignment).
  `architecture/phase-{1,2,3}-overview.md`. `examples/quickstart.py` +
  `replay_demo.py` + `diff_demo.py`.

## Decisions locked
- Stack: Python SDK (+ TS/React frontend at Phase 6). [[02-system-architecture]]
- SCP = external boundary behind stub ports. [[11-trust-boundaries]]
- Packaging uv+hatchling, **zero runtime deps**. ULID ids. Default store
  `LocalJSONStore` with **inline payloads** in Phase 1 (BlobStore exists, opt-in).
- Persistence is **synchronous** (once per trace, off the per-step hot path) —
  justified by the benchmark; async batching deferred to server-side ingest.

## What's next (NOT started — needs explicit approval per STOP CONDITION)
**Phase 4 — Context Snapshot Engine.** Proposed first steps: `Snapshot` domain
(prompt/memory-ref/policy/tool-registry/env); `SnapshotStore` port + adapter;
`snapshot(scope)` API + CLI; tests + ADR-0006. Exit criteria in
[[implementation-status]]. See [[09-storage-model]] and [[10-context-model]].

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

See also: [[30-session-handoff]], [[26-active-initiatives]], [[03-current-state]].
