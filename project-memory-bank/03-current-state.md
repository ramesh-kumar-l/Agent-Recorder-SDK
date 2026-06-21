# 03 — Current State

_Last updated: 2026-06-21 — Phase 3 complete._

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
  regression harness. Deterministic + < 500ms. 91 tests green; ruff +
  mypy(strict) clean.
- ✅ Tooling: uv + hatchling, CI workflow. ADR-0001/0002/0003/0004/0005.

## What does NOT exist yet
- ❌ Phase 4 (Context Snapshot) and later — not started (gated on approval).
- ❌ Frontend (Phase 6).
- ❌ Vendor auto-instrumentation (`instrument()` is a no-op) and replay `live`
  mode (`ReplayMode.LIVE` modeled but guarded).

## Active phase
**None in progress.** Next candidate: **Phase 4 — Context Snapshot Engine**
(awaiting explicit user approval per STOP CONDITION). See [[implementation-status]].

## Decisions made at Phase 1 kickoff (now locked)
- Packaging: **uv + hatchling**, zero runtime deps — ADR-0001.
- Ids: **ULID** — ADR-0002.
- Default store: **LocalJSONStore**, inline payloads in Phase 1 — ADR-0003.
- Tests: pytest + hypothesis + pytest-benchmark — see [[15-testing-strategy]].

See also: [[04-roadmap]], [[26-active-initiatives]], [[30-session-handoff]].
