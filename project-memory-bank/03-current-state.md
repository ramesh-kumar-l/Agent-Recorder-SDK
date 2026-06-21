# 03 — Current State

_Last updated: 2026-06-21_

## Repository
- Branch: `develop` (main branch: `main`).
- Contents: `LICENSE`, stub `README.md`, and `project-memory-bank/` (this bootstrap).
- No SDK code, no tests, no frontend yet.

## What exists
- ✅ Memory bank bootstrapped (21 files).
- ✅ Stack decided: Python SDK + TypeScript/React frontend.
- ✅ SCP treated as external boundary behind ports/adapters.

## What does NOT exist yet
- ❌ Repository scaffold (`sdk/ tests/ frontend/ docs/ examples/ architecture/ adrs/ benchmarks/`).
- ❌ Any domain model code.
- ❌ Phase 1 (Execution Recording) — not started.
- ❌ Tooling (packaging, lint, CI, test runners).

## Active phase
**None in progress.** Next candidate: **Phase 1 — Execution Recording** (awaiting explicit user approval per STOP CONDITION).

## Open decisions deferred to phase kickoff
- Python packaging tool (uv / poetry / hatch) — ADR at Phase 1.
- Default local store format (JSON files vs SQLite) — see [[09-storage-model]].
- Test framework specifics (pytest + hypothesis) — see [[15-testing-strategy]].

See also: [[04-roadmap]], [[26-active-initiatives]], [[30-session-handoff]].
