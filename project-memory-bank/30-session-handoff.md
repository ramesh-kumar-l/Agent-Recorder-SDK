# 30 — Session Handoff

_Last updated: 2026-06-21 — Phase 4 complete._

## Read order for next session
Per MEMORY BANK FIRST PRINCIPLE, read `project-memory-bank/` 00→18, then 26, then
**`active-context.md`** and **`implementation-status.md`**, then this file.

## Where we are
- **Phase 1 — Execution Recording: COMPLETE.**
- **Phase 2 — Replay Engine: COMPLETE.**
- **Phase 3 — Diff Engine: COMPLETE.**
- **Phase 4 — Context Snapshot Engine: COMPLETE.** Immutable, redacted context
  snapshots on top of Phases 1–3. 105 tests green, ruff + mypy(strict) clean,
  CLI + examples work. Repo releasable.

## What was just done (Phase 4)
- `domain/snapshot.py`: `Snapshot`/`SnapshotScope`/`PromptContext`/
  `PromptMessage`/`MemoryRef`/`PolicyRef`/`ToolSpec` (immutable).
- `ports/snapshot_store.py`: `SnapshotStore` (new driven port).
- `adapters/storage/local_snapshot_store.py`: `LocalSnapshotStore` (atomic JSON,
  `<root>/snapshots/<id>.json`, ULID newest-first).
- `application/snapshot/engine.py`: `SnapshotEngine` (`capture`; redact-before-
  persist; memory/policy stored as references only).
- `serialization/snapshot_codec.py` (snapshot↔dict round-trip).
- Wiring: `build_snapshot_engine`, `ar.snapshot`/`get_snapshot`/`list_snapshots`,
  `agent-recorder snapshots` (list) + `agent-recorder snapshot <id>` (show) CLI.
- Tests: unit + integration (facade round-trip + redaction) + determinism
  property harness. ADR-0006, `architecture/phase-4-overview.md`,
  `examples/snapshot_demo.py`.

## What's next (NOT started — needs explicit approval)
**Phase 5 — Root Cause Analysis.** First actions at kickoff:
1. `RcaReport` domain model (failure summary + decision path + contributing
   factors) over the existing trace/replay/diff/snapshot artifacts.
2. `RcaEngine` + `rca(trace_id)` use case + composition root + `ar.rca` API.
3. ADR-0007; `agent-recorder rca <trace_id>` CLI; tests + example.
Acceptance: explains a failure & decision path from a stored trace; tests green.
See [[05-domain-model]] and [[07-replay-model]].

## Guardrails reminder
- Additive only, no breaking changes, no regressions.
- Never rebuild SCP memory/trust/retrieval/governance. See [[11-trust-boundaries]].
- STOP after each phase; wait for approval.
- Output Understanding → Architecture Impact → Files → Plan → Risks → Validation
  before implementing.

## How to run
`uv pip install -e ".[dev]"` then `uv run ruff check sdk tests && uv run mypy &&
uv run pytest`. Demos: `python examples/quickstart.py`,
`python examples/replay_demo.py`, `python examples/diff_demo.py`,
`python examples/snapshot_demo.py`. CLI: `agent-recorder replay <trace_id>`,
`agent-recorder diff <left> <right>`, `agent-recorder snapshots`,
`agent-recorder snapshot <id>`.

See also: [[active-context]], [[implementation-status]], [[03-current-state]],
[[26-active-initiatives]], [[04-roadmap]], [[07-replay-model]], [[08-diff-model]],
[[09-storage-model]], [[11-trust-boundaries]].
