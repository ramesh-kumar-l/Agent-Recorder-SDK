# 03 — Current State

_Last updated: 2026-06-21 — Phase 5 complete._

## Repository
- Branch: `develop` (main branch: `main`).
- Contents: working SDK at `sdk/agent_recorder/`, `tests/`, `adrs/`,
  `architecture/`, `examples/`, `.github/workflows/ci.yml`, `pyproject.toml`,
  `project-memory-bank/`, `LICENSE`, `README.md`.

## What exists
- ✅ Memory bank (21 files + `implementation-status.md` + `active-context.md`).
- ✅ Stack decided: Python SDK + TypeScript/React frontend.
- ✅ SCP treated as external boundary behind stub ports/adapters.
- ✅ **Phase 1 — Execution Recording: COMPLETE.** Domain, ports, serialization,
  redaction, adapters (LocalJSONStore/BlobStore/JsonExporter/UlidIdGen),
  Recorder, public API + CLI.
- ✅ **Phase 2 — Replay Engine: COMPLETE.** `ReplaySession` domain, `ReplayEngine`
  + reducer/timeline/cursor, `replay_codec`, `ar.replay`/`replay_cursor`,
  `agent-recorder replay` CLI. Deterministic + < 200ms.
- ✅ **Phase 3 — Diff Engine: COMPLETE.** `TraceDiff` domain, `DiffEngine` +
  signature/alignment, `diff_codec`, `ar.diff`, `agent-recorder diff` CLI.
  Structural alignment + content-hash moves, 5-way classification, golden
  regression harness. Deterministic + < 500ms.
- ✅ **Phase 4 — Context Snapshot Engine: COMPLETE.** `Snapshot` domain,
  `SnapshotEngine`, `SnapshotStore` port + `LocalSnapshotStore`, `snapshot_codec`,
  `ar.snapshot`/`get_snapshot`/`list_snapshots`, `agent-recorder snapshots`/
  `snapshot <id>` CLI. Prompt/memory-ref/policy/tool-registry/env; references
  only for SCP memory/policy; redaction before persistence. Deterministic +
  exact round-trip.
- ✅ **Phase 5 — Root Cause Analysis: COMPLETE.** `RcaReport` domain, `RcaEngine`
  (replay-assisted) + finding-rule library, `rca_codec`, `ar.rca(trace_id)`,
  `agent-recorder rca <trace_id>` CLI. Root cause = earliest failing span;
  decision path with failure flagged; conservative deterministic anomaly rules.
  On-demand (no new persistence); deterministic + exact round-trip. 120 tests
  green; ruff + mypy(strict) clean.
- ✅ Tooling: uv + hatchling, CI workflow. ADR-0001…0007.

## What does NOT exist yet
- ❌ Phase 6 (Visualization Platform / frontend + HTTP API) and later — not
  started (gated on approval).
- ❌ Vendor auto-instrumentation (`instrument()` is a no-op) and replay `live`
  mode (`ReplayMode.LIVE` modeled but guarded).

## Active phase
**None in progress.** Next candidate: **Phase 6 — Visualization Platform**
(awaiting explicit user approval per STOP CONDITION). See [[implementation-status]].

## Decisions made at Phase 1 kickoff (now locked)
- Packaging: **uv + hatchling**, zero runtime deps — ADR-0001.
- Ids: **ULID** — ADR-0002.
- Default store: **LocalJSONStore**, inline payloads in Phase 1 — ADR-0003.
- Tests: pytest + hypothesis + pytest-benchmark — see [[15-testing-strategy]].

See also: [[04-roadmap]], [[26-active-initiatives]], [[30-session-handoff]].
