# 15 — Testing Strategy

Every phase's quality gate requires all categories to pass. No phase ships otherwise.

## Test categories
| Category | Purpose | Tooling (Python) |
|---|---|---|
| Unit | Domain logic, value objects, redaction rules | pytest |
| Property | Invariants (immutability, ordering, serialization round-trip) | hypothesis |
| Integration | Use cases across ports + real adapters (local store, exporters) | pytest |
| Replay | Trace → replay determinism (Phase 2+) | pytest |
| Regression | Golden traces vs. baselines via diff engine (Phase 3+) | pytest + diff |
| Performance | Capture overhead, replay/diff latency budgets | pytest-benchmark |
| Contract | Public API & schema stability | schema snapshot tests |
| Frontend | Components + flows (Phase 6) | vitest + Playwright |

## Golden testing
- Curated golden traces (per integration: openai/anthropic/langgraph/...).
- Round-trip: record → serialize → deserialize → equal.
- Regression: re-run produces a trace that diffs clean against golden within tolerances. See [[08-diff-model]].

## Determinism harness
- Mock vendor adapters keyed by span identity for reproducible LLM/tool outputs. See [[07-replay-model]].
- Frozen `Clock` and `IdGen` ports for stable ids/timestamps in tests.

## Performance gates (CI)
- Capture overhead < 5% (vs. uninstrumented baseline). See [[16-performance-targets]].
- Replay < 200ms, diff < 500ms on reference traces.

## Coverage philosophy
- 100% of domain + application layers; adapters covered by integration.
- Tests-first for bugs and validation (reproduce → fix → green), per project guidelines.

## CI
- Lint + type-check (ruff + mypy) + full suite on PR; perf suite on main.
- Repo stays releasable after every phase.

See also: [[16-performance-targets]], [[13-api-contracts]].
