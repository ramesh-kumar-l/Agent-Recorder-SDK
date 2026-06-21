# Phase 3 Architecture — Diff Engine

Additive to Phases 1–2. Diff reuses the same hexagonal/DDD structure and the same
`Clock`/`IdGen`/`TraceStore` ports; it adds one pure domain artifact
(`TraceDiff`) and one use case (`DiffEngine`). Nothing in the capture or replay
paths changes. See `project-memory-bank/08-diff-model.md` and ADR-0005.

```
 driving adapters              application                  domain (pure)
 ┌────────────────┐  diff()    ┌──────────────┐   builds    ┌───────────────┐
 │ api.facade     │ ─────────▶ │ DiffEngine    │ ─────────▶  │ TraceDiff     │
 │ diff/          │            │ (Diff use     │             │  SpanDiff     │
 │ CLI: diff      │            │  case)        │             │  FieldDelta   │
 │ golden harness │            └──────┬───────┘              │  OutcomeDelta │
 └────────────────┘                   │ reads (never mutates)└───────────────┘
                                       ▼
                        ports ──▶ TraceStore · Clock · IdGen
                                       │ driven adapters
                                       ▼
                          LocalJSONStore · SystemClock · UlidIdGen
                          (determinism harness: FrozenClock · SequenceIdGen)
```

## Diff sequence

1. `ar.diff(left_id, right_id)` → `DiffEngine.diff` loads both immutable
   `Trace`s from the `TraceStore` (raises `DiffError` if either is missing).
2. `alignment.keyed_spans` maps each span to its structural key
   `(parent_path, kind, name, ordinal)` in deterministic timeline order;
   `align` partitions into matched pairs, left-only and right-only sets.
3. Matched pairs are compared on their behaviour-bearing view
   (`status`+`attributes`+`error`): empty delta → `unchanged`, else `modified`
   with flattened `FieldDelta`s.
4. Left/right-only leftovers are reconciled by `content_hash`: identical content
   → `moved` pair; remainder → `removed` / `added`.
5. The engine computes the `OutcomeDelta` (status, token, cost, duration),
   stamps `diff_id` (`IdGen`) and `created_at` (`Clock`), and returns an
   immutable `TraceDiff` with `span_diffs` sorted deterministically.

## Determinism

A diff reads only the two immutable traces plus injected ports. With
`FrozenClock`+`SequenceIdGen` two diffs of the same pair serialize to identical
canonical bytes — the determinism harness asserts exactly this, and
`diff(a, a)` is always clean. Same mechanism as Phases 1–2, not a new code path.

## Module layout (added under `sdk/agent_recorder/`)

```
domain/diff.py                ChangeKind, FieldDelta, SpanDiff, DiffSummary,
                              OutcomeDelta, TraceDiff
domain/errors.py              + DiffError
application/diff/
  signature.py                comparable view, content_hash, field deltas
  alignment.py                structural keys + matched/left-only/right-only
  engine.py                   DiffEngine (the use case)
serialization/diff_codec.py   TraceDiff <-> dict (exact round-trip)
application/config.py         + build_diff_engine (composition root)
api/facade.py                 + diff()
cli/main.py                   + `diff` subcommand
tests/golden/                 committed baseline + regression harness
```

## Invariants enforced
- `TraceDiff` and its parts are immutable (frozen dataclasses).
- Diff never mutates the source traces (unit-tested).
- Diff is deterministic (byte-stable harness; `diff(a, a)` is clean).
- Diff latency < 500 ms on the reference pair (gated benchmark).
- Alignment is by structure (`parent_path`/kind/name/ordinal), never by span id.
- Move detection is content-exact; move+modify surfaces as remove+add.
