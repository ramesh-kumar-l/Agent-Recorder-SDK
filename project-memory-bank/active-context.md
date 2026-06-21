# Active Context

_The compressed "save state." Read this first on resume, after the numbered
memory-bank files. Update before ending any major feature._

_Last updated: 2026-06-21 — Phase 2 complete._

## Where we are
**Phase 2 — Replay Engine: COMPLETE.** On top of Phase 1, the SDK now
deterministically replays a stored trace: `ReplaySession` + `ar.replay` /
`ar.replay_cursor`, `agent-recorder replay` CLI, byte-stable determinism harness,
< 200ms latency gate. 75 tests green; ruff + mypy(strict) clean. Repo releasable.
See [[implementation-status]] and [[07-replay-model]].

## What exists now
- Working Python package at `sdk/agent_recorder/` (hexagonal/DDD, zero runtime deps).
- Phase 1 capture (record→redact→store→export) + Phase 2 replay
  (`application/replay/` + `domain/replay.py` + `serialization/replay_codec.py`).
- Tooling: `pyproject.toml` (uv + hatchling), `.github/workflows/ci.yml`.
- Tests at `tests/{unit,property,integration,benchmark}`.
- ADR-0001 (uv/hatchling, zero-dep), ADR-0002 (ULID), ADR-0003 (LocalJSONStore +
  inline default), ADR-0004 (replay determinism). `architecture/phase-1-overview.md`
  + `phase-2-overview.md`. `examples/quickstart.py` + `replay_demo.py`.

## Decisions locked
- Stack: Python SDK (+ TS/React frontend at Phase 6). [[02-system-architecture]]
- SCP = external boundary behind stub ports. [[11-trust-boundaries]]
- Packaging uv+hatchling, **zero runtime deps**. ULID ids. Default store
  `LocalJSONStore` with **inline payloads** in Phase 1 (BlobStore exists, opt-in).
- Persistence is **synchronous** (once per trace, off the per-step hot path) —
  justified by the benchmark; async batching deferred to server-side ingest.

## What's next (NOT started — needs explicit approval per STOP CONDITION)
**Phase 3 — Diff Engine.** Proposed first steps: span alignment by
(parent_path, kind, name, ordinal) + content hash; classify
unchanged/modified/added/removed/moved; `Diff` model + `diff(a, b)` API over
traces and/or replay sessions; diff < 500ms; golden regression harness;
`agent-recorder diff` CLI; ADR-0005. Exit criteria in [[implementation-status]].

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
- Blob offloading implemented + tested but not wired into the default record path.
- Benchmark gates: per-span capture < 50µs; replay < 200ms on a 50-span trace.

See also: [[30-session-handoff]], [[26-active-initiatives]], [[03-current-state]].
