# Phase 2 Architecture — Replay Engine

Additive to Phase 1. Replay reuses the same hexagonal/DDD structure and the same
`Clock`/`IdGen`/`TraceStore` ports; it adds one pure domain artifact
(`ReplaySession`) and one use case (`ReplayEngine`). Nothing in the capture path
changes. See `project-memory-bank/07-replay-model.md` and ADR-0004.

```
 driving adapters              application                  domain (pure)
 ┌────────────────┐  replay()  ┌──────────────┐   builds    ┌───────────────┐
 │ api.facade     │ ─────────▶ │ ReplayEngine  │ ─────────▶  │ ReplaySession │
 │ replay/        │            │ (Replay use   │             │  ReplayStep   │
 │ replay_cursor  │            │  case)        │             │  ReplayResult │
 │ CLI: replay    │            └──────┬───────┘              └───────────────┘
 └────────────────┘                   │ reads (never mutates)
                                       ▼
                        ports ──▶ TraceStore · Clock · IdGen
                                       │ driven adapters
                                       ▼
                          LocalJSONStore · SystemClock · UlidIdGen
                          (determinism harness: FrozenClock · SequenceIdGen)
```

## Replay sequence (reconstructive)

1. `ar.replay(trace_id)` → `ReplayEngine.replay` loads the immutable `Trace`
   from the `TraceStore` (raises `ReplayError` if missing).
2. `order_spans` sorts spans into the deterministic timeline `(started_at,
   span_id)` — parents before children.
3. `reducer.build_steps` folds the ordered spans into a running state,
   emitting one `ReplayStep` per span with `state_before`/`state_after`
   snapshots (token totals + tool/retrieval/decision/error refs).
4. The engine stamps `replay_id` (`IdGen`) and `created_at` (`Clock`) and
   returns an immutable `ReplaySession` whose `result` echoes the trace's
   terminal status and output.
5. `ReplayCursor` wraps the session for interactive `next`/`prev`/`goto`/`state`
   walking. The session itself is immutable; the cursor holds only a position.

## Determinism

A replay reads only the immutable trace plus injected ports. With
`FrozenClock`+`SequenceIdGen` two replays of the same trace serialize to
identical canonical bytes — the determinism harness asserts exactly this. This
is the same mechanism Phase 1 uses for byte-stable traces, not a new code path.

## Module layout (added under `sdk/agent_recorder/`)

```
domain/replay.py              ReplayMode, ReplayStep, ReplayResult, ReplaySession
domain/errors.py              + ReplayError
application/replay/
  timeline.py                 deterministic span ordering
  reducer.py                  state folding -> steps
  engine.py                   ReplayEngine (the use case)
  cursor.py                   ReplayCursor (step-through)
serialization/replay_codec.py ReplaySession <-> dict (exact round-trip)
application/config.py         + build_replay_engine (composition root)
api/facade.py                 + replay() / replay_cursor()
cli/main.py                   + `replay` subcommand
```

## Invariants enforced
- `ReplaySession`/`ReplayStep` are immutable (frozen dataclasses).
- Replay never mutates the source trace (property-tested).
- Reconstructive replay is offline and deterministic (byte-stable harness).
- Replay latency < 200 ms on the reference trace (gated benchmark).
- `live` mode is modeled but guarded until agent-code + vendor-mock ports land.
