# 26 — Active Initiatives

_Last updated: 2026-06-21_

## In progress
- ✅ **Memory bank bootstrap** — 21 files. Complete.
- ✅ **Phase 1 — Execution Recording** — Complete. SDK records→redacts→stores→
  exports; CLI + example. See [[implementation-status]] and [[active-context]].
- ✅ **Phase 2 — Replay Engine** — Complete. Deterministic reconstructive replay:
  `ReplaySession` + `ar.replay`/`replay_cursor`, `agent-recorder replay` CLI,
  byte-stable harness, < 200ms gate. ADR-0004. See [[07-replay-model]].
- ✅ **Phase 3 — Diff Engine** — Complete. Deterministic trace diff: `TraceDiff`
  + `ar.diff`, `agent-recorder diff` CLI, structural alignment + content-hash
  moves, 5-way classification, golden regression harness, < 500ms gate. 91 tests
  green; ruff + mypy(strict) clean. ADR-0005. See [[08-diff-model]].

## Next up (awaiting explicit approval — STOP CONDITION)
- ⏭️ **Phase 4 — Context Snapshot Engine.** Not started. Requires user go-ahead.
  - First steps: `Snapshot` model (prompt/memory-ref/policy/tool-registry/env),
    `SnapshotStore`, `snapshot(scope)` API + CLI, ADR-0006.
    See [[10-context-model]] and [[09-storage-model]].

## Decisions locked
- Stack: **Python SDK + TypeScript/React frontend**.
- SCP: **external boundary behind stub ports/adapters**. See [[11-trust-boundaries]].
- Packaging **uv + hatchling**, zero runtime deps (ADR-0001); **ULID** ids
  (ADR-0002); default **LocalJSONStore** + inline payloads (ADR-0003).

## Risks being tracked
- Capture overhead (<5%): **validated** — per-span ≈ 7µs (0.7% of a 1ms step),
  gated in CI. See [[16-performance-targets]].
- Replay latency (<200ms): **validated** — 50-span reference trace, gated in CI.
- Diff latency (<500ms): **validated** — 50-span reference pair, gated in CI.
- Replay step snapshots are O(N²) memory for very large traces (delta-encoding is
  the documented future lever, ADR-0004).
- Diff move detection is content-exact and field deltas treat lists as whole
  values; semantic prompt diff (SCP Query) deferred (ADR-0005).
- Vendor auto-instrumentation fragility across openai/anthropic/langgraph churn
  (deferred; `instrument()` and replay `live` mode are guarded).
- Inline-payload default could bloat large traces — BlobStore offloading ready to
  switch on (ADR-0003).

See also: [[03-current-state]], [[04-roadmap]], [[30-session-handoff]].
