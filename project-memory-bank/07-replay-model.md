# 07 — Replay Model (Phase 2)

## Goal
Deterministic replay of a recorded `Trace`: reconstruct the timeline, play step-by-step, restore state.

## Replay modes
1. **Reconstructive replay** (default, deterministic) — re-derive the timeline from stored spans without calling external services. Pure, fast, offline. The "flight recorder playback".
2. **Live re-execution** (optional) — re-run the agent against captured inputs, substituting recorded responses for non-deterministic calls (LLM/tool) via a **mock layer keyed by span identity**. Used for "what changed" investigations.

## Determinism strategy
- Replay reads only the immutable Trace; no hidden state.
- Non-deterministic boundaries (clock, randomness, network) are **ports** — during live replay they are backed by recorded values (`Clock`, `IdGen`, vendor mock adapters).
- A replay over the same trace always yields the same `ReplaySession`.

## ReplaySession
```jsonc
{
  "replay_id": "01J...",
  "source_trace_id": "01J...",
  "mode": "reconstructive|live",
  "created_at": "...",
  "steps": [ { "span_id": "...", "index": 0, "state_before": {}, "state_after": {} } ],
  "result": { "status": "ok", "output_ref": "..." }
}
```

## State restoration
- Timeline = topological order of spans by start time + parent chain.
- "State" at step N = accumulated context refs, tool results, and decisions up to N.
- Step-through API exposes `next()`, `prev()`, `goto(index)`, `state_at(index)`.

## Constraints
- Replay latency target < 200ms for typical traces. See [[16-performance-targets]].
- Replay never mutates the source trace.
- Live re-execution requires the original agent code/version; reconstructive does not.

See also: [[06-trace-model]], [[08-diff-model]].
