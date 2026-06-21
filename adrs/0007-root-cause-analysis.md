# ADR-0007 — Root Cause Analysis Engine

- Status: Accepted
- Date: 2026-06-21
- Phase: 5

## Context
Phase 5 adds the explainability layer: given a recorded `Trace`, explain *why*
it ended as it did (project-memory-bank/05-domain-model.md, ubiquitous language:
"RCA = explain why a Trace ended as it did"). The roadmap deliverables are a
failure & decision-path explanation, anomaly detection, `RcaReport` +
`rca(trace_id)`, and **replay-assisted** debugging. Analysis must be
deterministic, must never mutate the source trace, and must never reimplement
SCP reasoning — it works only from the immutable artifacts the SDK already owns.

## Decision
- **`RcaReport` is an immutable domain artifact** (frozen dataclass, like
  `Trace`/`ReplaySession`/`TraceDiff`): `rca_id`, `trace_id`, `created_at`,
  `status`, a human-readable `summary`, an optional `RootCause`, an ordered
  `decision_path` of `DecisionStep`s, and a list of `Finding`s. A `Finding` has
  a stable machine code, a `Severity` (info/warning/error/critical), a summary,
  an optional `span_id`, and a structured `detail`.
- **Replay-assisted reconstruction.** `RcaEngine` depends on the Phase 2
  `ReplayEngine`: it reconstructs the trace into a `ReplaySession` and derives
  the decision path from the replay's deterministic timeline order. This reuses
  tested ordering/state-folding instead of duplicating it, and literally makes
  RCA "replay-assisted" rather than re-deriving the timeline.
- **Root cause = earliest failing span.** A span is "failing" if its status is
  `error`/`timeout`/`cancelled` or it carries an `ErrorInfo`. The first such span
  in timeline order is the root-cause candidate and is flagged `is_failure` on
  the decision path. This is unambiguous and deterministic; it never guesses
  causality beyond temporal precedence.
- **Findings are a small library of independent, pure rules** (`findings.py`):
  span errors, timeouts, cancellations, empty retrievals
  (`result_count == 0`/empty result list), recovered errors (trace ok despite
  failing spans), and missing output on success. Each rule fires only on an
  unambiguous signal — **no invented thresholds** (no "slow span"/"token spike"
  heuristics without a defined budget). Adding a rule never changes the others.
- **Determinism via injected ports, not special-casing.** `RcaEngine` takes
  `Clock` + `IdGen` + `TraceStore` + `ReplayEngine` — the same composition
  pattern as the other engines. With `FrozenClock`/`SequenceIdGen` (the
  determinism harness) the same trace yields a **byte-identical** report;
  findings keep timeline order, then trace-level findings, so ordering is stable.
- **No new persistence.** Reports are computed on demand from a stored trace
  (well within budget); there is no `RcaStore`. The result is serializable
  (`rca_codec`, exact round-trip) for the CLI and future UI. Surface:
  `ar.rca(trace_id)` + `agent-recorder rca <trace_id>`.
- **RCA surfaces typed errors.** Like replay/diff/snapshot, RCA is an explicit
  analysis operation off the capture hot path, so a missing trace raises
  `RcaError` rather than degrading silently.

## Rationale
- Reusing the immutable trace + replay timeline + a thin rule library delivers
  every Phase 5 exit criterion with zero new infrastructure and one consistent
  composition model — simplicity-first.
- A rule library (vs. one monolithic analyzer) keeps each heuristic small,
  independently testable, and honest about what it can claim, and keeps files
  well under the 300-line limit.

## Consequences / tradeoffs
- **Causality is temporal, not semantic.** The earliest failure is reported as
  the root cause; RCA does not infer that a later error was *caused* by an
  earlier success. Accepted for Phase 5: it never misattributes blame, and
  deeper causal/semantic reasoning is exactly SCP's domain (trust boundary,
  project-memory-bank/11-trust-boundaries.md), not something to reimplement here.
- **The rule set is intentionally conservative.** Performance/cost anomalies are
  out of scope until a defined budget exists, to avoid noisy false positives.
  New rules are additive and cheap to add later.
- **No latency gate.** Like the snapshot phase, no performance budget is in the
  exit criteria; RCA reuses the already-gated replay (< 200 ms) and adds only a
  linear pass, so no separate benchmark is introduced speculatively.

## Alternatives rejected
- **A standalone analyzer that re-walks the trace itself**: rejected — it would
  duplicate Phase 2's timeline/state logic and drift from it; depending on
  `ReplayEngine` keeps one source of truth and satisfies "replay-assisted".
- **Persisting every `RcaReport`**: rejected — reports are cheap to recompute and
  on-demand keeps the surface minimal (same call made for diff in ADR-0005).
- **ML/embedding-based anomaly scoring**: rejected for Phase 5 — non-deterministic,
  dependency-heavy, and squarely SCP territory; the deterministic rule library
  meets the exit criteria without crossing the trust boundary.
