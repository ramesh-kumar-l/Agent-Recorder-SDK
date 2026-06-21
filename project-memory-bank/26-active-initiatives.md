# 26 — Active Initiatives

_Last updated: 2026-06-21_

## In progress
- ✅ **Memory bank bootstrap** — 21 files. Complete.
- ✅ **Phase 1 — Execution Recording** — Complete. SDK records→redacts→stores→
  exports; CLI + example; 56 tests green; ruff + mypy(strict) clean. See
  [[implementation-status]] and [[active-context]].

## Next up (awaiting explicit approval — STOP CONDITION)
- ⏭️ **Phase 2 — Replay Engine.** Not started. Requires user go-ahead.
  - First steps: `ReplaySession` model, `replay(trace_id, mode)`, reconstructive
    replay, determinism harness (vendor-mock ports), `replay` CLI, ADR-0004.

## Decisions locked
- Stack: **Python SDK + TypeScript/React frontend**.
- SCP: **external boundary behind stub ports/adapters**. See [[11-trust-boundaries]].
- Packaging **uv + hatchling**, zero runtime deps (ADR-0001); **ULID** ids
  (ADR-0002); default **LocalJSONStore** + inline payloads (ADR-0003).

## Risks being tracked
- Capture overhead (<5%): **validated** — per-span ≈ 7µs (0.7% of a 1ms step),
  gated in CI. See [[16-performance-targets]].
- Vendor auto-instrumentation fragility across openai/anthropic/langgraph churn
  (deferred; `instrument()` is currently a safe no-op).
- Inline-payload default could bloat large traces — BlobStore offloading ready to
  switch on (ADR-0003).

See also: [[03-current-state]], [[04-roadmap]], [[30-session-handoff]].
