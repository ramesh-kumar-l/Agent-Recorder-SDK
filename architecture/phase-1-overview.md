# Phase 1 Architecture — Execution Recording

Hexagonal / DDD. Pure domain in the centre; everything external is a port with a
swappable adapter. See `project-memory-bank/02-system-architecture.md`.

```
 driving adapters                application                 domain (pure)
 ┌────────────────┐   record()   ┌──────────────┐  builds   ┌──────────────┐
 │ api.facade     │ ───────────▶ │ Recorder      │ ────────▶ │ Trace / Span │
 │ record_fn deco │              │ (RecordExec.) │           │ value objs   │
 │ CLI (read)     │              └──────┬───────┘           └──────────────┘
 └────────────────┘                     │ finalize
                                         ▼
                     ports ──▶ ┌───────────────────────────────────┐
                               │ Redactor   Serializer   Exporter   │
                               │ TraceStore BlobStore    Clock IdGen │
                               │ ScpMemory  ScpTrust     ScpQuery    │
                               └───────────────────────────────────┘
                                         │  driven adapters
                                         ▼
        DefaultRedactor · JsonSerializer · JsonExporter · LocalJSONStore
        LocalBlobStore · SystemClock · UlidIdGen · Stub SCP adapters
```

## Capture sequence

1. `ar.record(name, input=...)` → `Recorder.record` mints a ULID `trace_id`
   (via `IdGen`), timestamps it (`Clock`) and returns a mutable `ActiveTrace`.
2. `trace.span(kind, name)` returns an `ActiveSpan`; the parent is the current
   span on the trace's stack (implicit nesting), overridable explicitly.
3. On context exit, spans freeze into immutable `Span`s; the trace seals.
4. `Recorder.finalize`:
   - **sampling** decision (errors always kept),
   - **build** immutable `Trace` + roll up token/cost/duration `Totals`,
   - **redact** the wire-form dict (PII removed *before* any write),
   - **persist** via `TraceStore`,
   - **export** via each `Exporter`.
   All wrapped so a failure degrades to a logged warning — never raised into the
   host agent.

## Module layout (`sdk/agent_recorder/`)

```
domain/        ids, ulid, value_objects, span, trace, schema, errors   (no I/O)
ports/         clock, id_gen, store, serializer, exporter, redactor, scp
serialization/ timefmt, json_codec                  (domain <-> JSON, deterministic)
redaction/     detectors, default_redactor          (before-persistence)
adapters/      system_clock, ulid_id_gen, json_serializer
               storage/{local_json_store, local_blob_store}
               export/json_exporter   scp/stubs
application/   config (composition root), builders, recorder
api/           facade   cli/   main
testing.py     FrozenClock, SequenceIdGen           (deterministic doubles)
```

## Invariants enforced
- Traces/spans are immutable (frozen dataclasses).
- Every artifact carries `schema_version`.
- ULID ids sort by creation time.
- Redaction runs before persistence and is recorded as auditable `Redaction`s.
- The SDK never crashes the host agent.
