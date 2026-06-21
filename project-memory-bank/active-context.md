# Active Context

_The compressed "save state." Read this first on resume, after the numbered
memory-bank files. Update before ending any major feature._

_Last updated: 2026-06-21._

## Where we are
**Phase 1 — Execution Recording: COMPLETE.** The SDK records agent executions to
local JSON with redaction and export; CLI + example work; 56 tests green; ruff +
mypy(strict) clean. Repo is releasable. See [[implementation-status]].

## What exists now
- Working Python package at `sdk/agent_recorder/` (hexagonal/DDD, zero runtime deps).
- Tooling: `pyproject.toml` (uv + hatchling), `.github/workflows/ci.yml`.
- Tests at `tests/{unit,property,integration,benchmark}`.
- ADR-0001 (uv/hatchling, zero-dep), ADR-0002 (ULID), ADR-0003 (LocalJSONStore +
  inline default). `architecture/phase-1-overview.md`. `examples/quickstart.py`.

## Decisions locked
- Stack: Python SDK (+ TS/React frontend at Phase 6). [[02-system-architecture]]
- SCP = external boundary behind stub ports. [[11-trust-boundaries]]
- Packaging uv+hatchling, **zero runtime deps**. ULID ids. Default store
  `LocalJSONStore` with **inline payloads** in Phase 1 (BlobStore exists, opt-in).
- Persistence is **synchronous** (once per trace, off the per-step hot path) —
  justified by the benchmark; async batching deferred to server-side ingest.

## What's next (NOT started — needs explicit approval per STOP CONDITION)
**Phase 2 — Replay Engine.** Proposed first steps: `ReplaySession` domain model,
`replay(trace_id, mode)` use case, reconstructive replay from a stored trace, a
determinism harness (frozen Clock/IdGen already in `testing.py`; add vendor-mock
ports), `agent-recorder replay` CLI, ADR-0004 (replay determinism), tests,
example. Exit criteria in [[implementation-status]].

## How to run
```
uv pip install -e ".[dev]"
uv run ruff check sdk tests && uv run mypy && uv run pytest
python examples/quickstart.py
```

## Open items / debt (small)
- `instrument()` is a logged no-op until vendor auto-instrumentation (Phase 1+/2).
- Blob offloading implemented + tested but not wired into the default record path.
- Benchmark gate asserts per-span cost < 50µs (5% of a conservative 1ms step)
  rather than differencing noisy wall-clock timings.

See also: [[30-session-handoff]], [[26-active-initiatives]], [[03-current-state]].
