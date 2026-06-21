# ADR-0002 — ULID Identifiers

- Status: Accepted
- Date: 2026-06-21
- Phase: 1

## Context
Traces and spans need identifiers that are globally unique, collision-resistant,
and — critically — **time-sortable**, so a lexicographic sort of ids reconstructs
creation order without consulting timestamps. This underpins stable span
ordering, diff alignment (Phase 3), and newest-first listing.

## Decision
Use **ULID** (48-bit ms timestamp + 80-bit randomness, 26-char Crockford
base32) for both `trace_id` and `span_id`.

- Encoding is implemented in pure code (`domain/ulid.py`) — **no runtime
  dependency**, consistent with ADR-0001.
- Generation is a **port** (`IdGen`); the production adapter (`UlidIdGen`) draws
  time from the `Clock` port and randomness from `secrets`, and is **monotonic**
  within a millisecond (increments the random component) so same-ms ids still
  sort correctly. It is thread-safe for concurrent spans.
- A deterministic `SequenceIdGen` (in `testing.py`) yields byte-stable ids for
  tests and the future replay/diff determinism harness.

## Consequences
- `id_str_a < id_str_b` implies `a` was created no later than `b`.
- Ids are URL-safe and case-insensitive; filenames in `LocalJSONStore` sort
  newest-last (we reverse for listings).
- We avoid UUIDv4 (not sortable) and UUIDv7 (less ubiquitous tooling, still fine
  but ULID's base32 is friendlier in filenames/CLIs).

## Alternatives rejected
- **UUIDv4**: no time ordering.
- **Snowflake ids**: require coordinated worker ids; overkill for local-first.
