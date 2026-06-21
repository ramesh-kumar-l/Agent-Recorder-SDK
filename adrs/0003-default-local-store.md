# ADR-0003 — Default Local Store & Inline Payloads

- Status: Accepted
- Date: 2026-06-21
- Phase: 1

## Context
The Phase 1 default store must be zero-config and portable for local
development, while not foreclosing the reference-not-inline design needed at
scale (project-memory-bank/09-storage-model.md).

## Decision
- **Default `TraceStore` = `LocalJSONStore`**: one human-readable JSON file per
  trace at `.agent-recorder/traces/<trace_id>.json`. Writes are atomic
  (temp file + `os.replace`) so a crash never leaves a partial trace.
- **`BlobStore` (`LocalBlobStore`) ships and is tested** as the content-addressed
  primitive (`blobs/<sha256>`) for large payloads — but the **default record
  path inlines** payloads into the trace file.
- **Persistence is synchronous** at trace seal (once per trace, off the
  per-step hot path).

## Rationale
- A single self-contained JSON file is the most debuggable, copy-pasteable,
  diff-able artifact for local dev — best for <10-minute adoption.
- Span creation is the per-step hot path; persistence happens once per trace and
  the benchmark gate (per-span ≈ 7µs) shows the budget is met without async
  machinery. Async/batched persistence is a scaling lever for the server-side
  ingest path (Phase 7), not needed for the SDK hot path now.

## Consequences / tradeoffs
- **Deviation from "reference-not-inline default":** accepted for Phase 1 with
  eyes open. Offloading to `BlobStore` becomes the default when SQLite/remote
  stores land and trace sizes grow; the primitive and its tests already exist so
  the switch is additive.
- Very large inline payloads bloat trace files; users can redact or, later,
  enable blob offloading.

## Alternatives rejected
- **SQLite as default**: better for queries, but a binary file is less portable
  and less debuggable for first-run adoption. Planned as an opt-in store.
- **Async persistence by default**: adds shutdown/flush complexity for no
  measured benefit at current overhead.
