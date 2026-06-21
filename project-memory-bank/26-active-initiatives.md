# 26 — Active Initiatives

_Last updated: 2026-06-21_

## In progress
- ✅ **Memory bank bootstrap** — creating the 21 `project-memory-bank/` files. (Complete with this commit.)

## Next up (awaiting explicit approval — STOP CONDITION)
- ⏭️ **Phase 1 — Execution Recording.** Not started. Requires user go-ahead.
  - Pre-work at kickoff: repo scaffold (`sdk/ tests/ docs/ examples/ architecture/ adrs/ benchmarks/`), packaging tool decision (ADR), CI skeleton.

## Decisions locked
- Stack: **Python SDK + TypeScript/React frontend**.
- SCP: **external boundary behind ports/adapters** (stub adapters by default). See [[11-trust-boundaries]].

## Open decisions (defer to Phase 1 kickoff)
- Python packaging/build tool: uv vs poetry vs hatch → ADR-0001.
- Default local store: JSON files vs SQLite (both planned; pick the zero-config default) → see [[09-storage-model]].
- id scheme confirmation: ULID for trace/span ids → ADR-0002.

## Risks being tracked
- Capture overhead budget (<5%) is the hardest NFR; validate early with benchmarks. See [[16-performance-targets]].
- Vendor auto-instrumentation fragility across openai/anthropic/langgraph version churn.

See also: [[03-current-state]], [[04-roadmap]], [[30-session-handoff]].
