# ADR-0004 — Replay Engine & Determinism

- Status: Accepted
- Date: 2026-06-21
- Phase: 2

## Context
Phase 2 adds replay: turning a stored `Trace` into a playable `ReplaySession`.
The reference model (project-memory-bank/07-replay-model.md) defines two modes —
**reconstructive** (offline, deterministic re-derivation of the timeline) and
**live** (re-execution against captured inputs via vendor-mock ports). Live
re-execution depends on the original agent code and on auto-instrumentation,
which is still a documented no-op (ADR scope of Phase 1). Replay must be
deterministic, must never mutate the source trace, and must complete < 200 ms.

## Decision
- **Ship reconstructive replay only in Phase 2.** `ReplayMode.LIVE` exists in the
  domain enum but `ReplayEngine` raises `ReplayError` for it, with a message
  pointing at the requirement. This is an additive forward-hook, mirroring how
  Phase 1 shipped `instrument()` as a guarded no-op.
- **`ReplaySession` is an immutable domain artifact** (frozen dataclass, like
  `Trace`/`Span`): `replay_id`, `source_trace_id`, `mode`, `created_at`,
  `initial_state`, ordered `steps`, and a `result`. Each `ReplayStep` carries
  `state_before`/`state_after` snapshots.
- **Determinism via injected ports, not special-casing.** `ReplayEngine` takes
  `Clock` + `IdGen` + `TraceStore` — the same composition pattern as `Recorder`.
  With the production `SystemClock`/`UlidIdGen` each replay gets a fresh ULID and
  wall-clock stamp; with `FrozenClock`/`SequenceIdGen` (the determinism harness)
  the same trace yields **byte-identical** sessions. This reuses the Phase 1
  determinism mechanism rather than inventing a second one.
- **Timeline order = `(started_at, span_id)`.** A parent span opens before its
  children in capture, so start-time ordering already places parents first; the
  ULID tie-break keeps the order total and stable at any clock resolution.
- **State model is compact and reference-based.** The folded state accumulates
  token totals and lists of tools / retrievals / decisions / errors, each
  referencing spans by `span_id`/`name` — never inlining payloads. Replay stays
  small, fast and byte-stable.
- **No new persistence.** Replay is computed on demand from the trace (well under
  the 200 ms budget); there is no `ReplayStore`. The session is serializable
  (`replay_codec`) for CLI output and future use.

## Rationale
- Reconstructive replay delivers the Phase 2 exit criteria (playback, step-
  through, determinism, < 200 ms, CLI) with zero new infrastructure and no
  dependency on the unfinished instrumentation layer — simplicity-first.
- Driving determinism through the existing ports keeps one mental model for the
  whole SDK and makes the determinism harness a thin test, not a parallel code
  path.

## Consequences / tradeoffs
- **`state_before` + `state_after` per step is O(N²) in memory** for a trace of N
  spans, because each snapshot is O(N). Snapshots are tiny (id/name refs), so for
  typical traces this is negligible and well within the latency budget. For very
  large traces this is the first optimization lever: store only `state_after` and
  derive `state_before` from the previous step (the domain already exposes
  `state_at(index-1)`), or delta-encode. Deferred until a real large-trace need
  appears — not built speculatively.
- **Live re-execution is not yet available.** Accepted: it is gated behind agent
  code + vendor-mock ports and is a later increment.

## Alternatives rejected
- **Stamp `created_at`/`replay_id` deterministically from trace content** (to make
  replay pure without injected ports): rejected — it would diverge from the
  Phase 1 port pattern and produce non-unique ids across real replays.
- **Persist every ReplaySession to a store**: rejected for Phase 2 — replay is
  cheap to recompute and on-demand keeps the surface minimal. Revisit if sessions
  gain expensive live-mode results.
