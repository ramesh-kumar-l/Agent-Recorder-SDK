# ADR-0005 — Diff Engine & Span Alignment

- Status: Accepted
- Date: 2026-06-21
- Phase: 3

## Context
Phase 3 adds diff: comparing two stored `Trace`s to understand execution drift
and to assert a run matches a golden baseline (the regression framework). The
reference model (project-memory-bank/08-diff-model.md) requires aligning spans
across traces by a stable key `(parent_path, kind, name, ordinal)` refined by
content hash, classifying each as `unchanged | modified | added | removed |
moved`, computing field-level deltas for modified pairs, and an outcome delta.
Diffing must be deterministic, must never mutate the sources, and must complete
< 500 ms. Span ids and timestamps differ between runs and so cannot drive
alignment.

## Decision
- **`TraceDiff` is an immutable domain artifact** (frozen dataclass, like
  `Trace`/`ReplaySession`): `diff_id`, `left_trace_id`, `right_trace_id`,
  `created_at`, a `DiffSummary` of counts, an `OutcomeDelta`, and ordered
  `SpanDiff`s. Each `SpanDiff` carries the change kind, the aligned span ids
  (either side may be `None`), and `FieldDelta`s for modified pairs.
- **Align by structure, not identity.** The alignment key is
  `(parent_path, kind, name, ordinal)` where `parent_path` is the `(kind, name)`
  chain from the root to the span's parent and `ordinal` disambiguates siblings
  sharing the same `(parent_path, kind, name)`, assigned in deterministic
  timeline order (reusing Phase 2's `order_spans`). This ignores volatile
  `span_id`/timestamps so re-runs align even though their ids differ.
- **Compare only behaviour-bearing fields.** A span's comparable view is
  `status` + `attributes` + `error` (kind/name are part of the key). Matched
  pairs with an empty field-delta set are `unchanged`, otherwise `modified`.
  `field_deltas` is a flattened, sorted, structural diff (`attributes.params.
  temperature` style paths) — literal, deterministic, dependency-free.
- **Detect moves by content hash.** Spans whose structural key exists on only
  one side are leftovers. A `content_hash` (sha256 of kind+name+comparable view,
  via the existing `canonical_bytes`) reconciles leftovers: a left-only and a
  right-only span with identical content are a `moved` pair; the remainder are
  `removed` (left) / `added` (right). Leftovers are matched greedily in sorted
  order to keep the result deterministic.
- **Determinism via injected ports, not special-casing.** `DiffEngine` takes
  `Clock` + `IdGen` + `TraceStore` — the same composition pattern as
  `Recorder`/`ReplayEngine`. With `FrozenClock`/`SequenceIdGen` (the determinism
  harness) the same pair yields **byte-identical** diffs; `span_diffs` are sorted
  by `(kind, name, left_id, right_id)`.
- **No new persistence.** Diffs are computed on demand from two traces (well
  under the 500 ms budget); there is no `DiffStore`. The result is serializable
  (`diff_codec`) for CLI output and the regression harness.

## Rationale
- Structural keying + content-hash move detection delivers the Phase 3 exit
  criteria (alignment, 5-way classification, `diff(a,b)`, < 500 ms, golden
  harness) with zero new infrastructure, reusing `order_spans` and
  `canonical_bytes` — simplicity-first.
- Driving determinism through the existing ports keeps one mental model for the
  whole SDK; the determinism harness stays a thin test.

## Consequences / tradeoffs
- **Move detection is content-exact.** A span that is both moved *and* modified
  surfaces as `removed` + `added` rather than `moved`, because its content hash
  changes. Accepted for Phase 3: it is unambiguous and never misreports a move;
  fuzzy move+modify pairing is a later lever if a real need appears.
- **Field deltas treat lists as whole values.** A changed list emits one delta
  for the whole list rather than per-element edits. Accepted: attribute lists are
  small; element-level list diffing is deferred, not built speculatively.
- **Prompt/text semantic similarity is out of scope here.** The model notes an
  optional embedding-based prompt diff via the SCP Query port; Phase 3 ships the
  literal structural diff only and never reimplements retrieval
  (see project-memory-bank/11-trust-boundaries.md).

## Alternatives rejected
- **Align by `span_id`**: rejected — ids are per-run ULIDs, so no two real traces
  would ever align.
- **Full tree edit-distance (e.g. Zhang–Shasha)**: rejected for Phase 3 — far
  more code and non-obvious determinism for marginal benefit over positional
  keying + content-hash move detection; revisit only if positional keying proves
  too coarse on real traces.
- **Persist every TraceDiff**: rejected — diffs are cheap to recompute and
  on-demand keeps the surface minimal.
