# 26 — Active Initiatives

_Last updated: 2026-06-21_

## In progress
- ✅ **Memory bank bootstrap** — 21 files. Complete.
- ✅ **Phase 1 — Execution Recording** — Complete. SDK records→redacts→stores→
  exports; CLI + example. See [[implementation-status]] and [[active-context]].
- ✅ **Phase 2 — Replay Engine** — Complete. Deterministic reconstructive replay:
  `ReplaySession` + `ar.replay`/`replay_cursor`, `agent-recorder replay` CLI,
  byte-stable harness, < 200ms gate. 75 tests green; ruff + mypy(strict) clean.
  ADR-0004. See [[07-replay-model]].

## Next up (awaiting explicit approval — STOP CONDITION)
- ⏭️ **Phase 3 — Diff Engine.** Not started. Requires user go-ahead.
  - First steps: span alignment + classification, `Diff` model + `diff(a, b)`,
    golden regression harness, `diff` CLI, ADR-0005. See [[08-diff-model]].

## Decisions locked
- Stack: **Python SDK + TypeScript/React frontend**.
- SCP: **external boundary behind stub ports/adapters**. See [[11-trust-boundaries]].
- Packaging **uv + hatchling**, zero runtime deps (ADR-0001); **ULID** ids
  (ADR-0002); default **LocalJSONStore** + inline payloads (ADR-0003).

## Risks being tracked
- Capture overhead (<5%): **validated** — per-span ≈ 7µs (0.7% of a 1ms step),
  gated in CI. See [[16-performance-targets]].
- Replay latency (<200ms): **validated** — 50-span reference trace, gated in CI.
- Replay step snapshots are O(N²) memory for very large traces (delta-encoding is
  the documented future lever, ADR-0004).
- Vendor auto-instrumentation fragility across openai/anthropic/langgraph churn
  (deferred; `instrument()` and replay `live` mode are guarded).
- Inline-payload default could bloat large traces — BlobStore offloading ready to
  switch on (ADR-0003).

See also: [[03-current-state]], [[04-roadmap]], [[30-session-handoff]].
