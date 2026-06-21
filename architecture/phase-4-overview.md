# Phase 4 Architecture — Context Snapshot Engine

Additive to Phases 1–3. Snapshot reuses the same hexagonal/DDD structure and the
same `Clock`/`IdGen`/`Redactor` ports; it adds one pure domain artifact
(`Snapshot`), one use case (`SnapshotEngine`), and one new driven port
(`SnapshotStore`) with a local adapter. Nothing in the capture/replay/diff paths
changes. See `project-memory-bank/09-storage-model.md`,
`11-trust-boundaries.md` and ADR-0006.

```
 driving adapters             application                 domain (pure)
 ┌────────────────┐ snapshot()  ┌──────────────┐  builds   ┌───────────────┐
 │ api.facade     │ ──────────▶ │ SnapshotEngine│ ────────▶ │ Snapshot      │
 │ snapshot()     │             │ (Snapshot use │           │  PromptContext│
 │ CLI: snapshots │             │  case)        │           │  MemoryRef    │
 │      snapshot  │             └──────┬───────┘            │  PolicyRef    │
 └────────────────┘                    │ redact → persist   │  ToolSpec     │
                                        ▼                    └───────────────┘
                     ports ──▶ Redactor · SnapshotStore · Clock · IdGen
                                        │ driven adapters
                                        ▼
              DefaultRedactor · LocalSnapshotStore · SystemClock · UlidIdGen
              (determinism harness: FrozenClock · SequenceIdGen · NoopRedactor)
```

## Snapshot sequence

1. `ar.snapshot(scope, prompt=…, memory_refs=…, policy=…, tools=…, env=…)` →
   `SnapshotEngine.capture` assembles an immutable `Snapshot`, stamping
   `snapshot_id` (`IdGen`) and `created_at` (`Clock`).
2. The engine serializes the snapshot to its wire dict and runs the configured
   `Redactor` **before persistence** — PII in prompt messages and sensitive `env`
   keys are neutralised and recorded as audited `redactions`.
3. It rebuilds the domain object from the redacted dict (so the returned value is
   exactly what is stored) and writes it via `SnapshotStore.put`.
4. `ar.get_snapshot(id)` / `ar.list_snapshots()` (and the CLI) read snapshots
   back; memory and policy resolve to live SCP descriptions only on demand via
   the read-only SCP ports — the snapshot itself stores **references only**.

## Trust boundary

`MemoryRef`/`PolicyRef` carry just `id + version`. The snapshot never stores
SCP-owned memory or policy content — it is additive to SCP and cannot leak or
duplicate SCP state (`project-memory-bank/11-trust-boundaries.md`).

## Determinism

A snapshot is built only from the supplied context plus injected ports. With
`FrozenClock`+`SequenceIdGen`+`NoopRedactor` two captures of the same context
serialize to identical canonical bytes — the determinism harness asserts exactly
this and that the snapshot round-trips through its codec unchanged. Same
mechanism as Phases 1–3.

## Module layout (added under `sdk/agent_recorder/`)

```
domain/snapshot.py                  Snapshot, SnapshotScope, PromptContext,
                                    PromptMessage, MemoryRef, PolicyRef, ToolSpec
ports/snapshot_store.py             SnapshotStore (new driven port)
application/snapshot/engine.py      SnapshotEngine (the use case)
serialization/snapshot_codec.py     Snapshot <-> dict (exact round-trip)
adapters/storage/local_snapshot_store.py  LocalSnapshotStore (atomic JSON files)
application/config.py               + build_snapshot_engine (composition root)
api/facade.py                       + snapshot() / get_snapshot() / list_snapshots()
cli/main.py                         + `snapshots` (list) and `snapshot <id>` (show)
```

## Invariants enforced
- `Snapshot` and its parts are immutable (frozen dataclasses).
- Redaction runs before persistence; every change is audited (unit-tested).
- Memory and policy are stored as references only — never SCP content.
- Snapshot capture is deterministic (byte-stable harness; exact codec round-trip).
- Capture never mutates the caller's inputs (the engine copies `env`).
- `snapshot()` surfaces typed errors (explicit op, not the fail-safe hot path).
