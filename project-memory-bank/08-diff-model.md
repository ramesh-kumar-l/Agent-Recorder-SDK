# 08 — Diff Model (Phase 3)

## Goal
Understand execution drift by comparing two traces (or a trace vs. a replay).

## Diff dimensions
- **Structural**: span tree shape — added/removed/reordered spans.
- **Prompt delta**: changes to prompt/messages fed to LLM spans.
- **Context delta**: changes to context/memory refs used.
- **Tool delta**: tool selection, args, outputs.
- **Decision delta**: different choices / rationales at decision spans.
- **Outcome delta**: status, output, tokens, cost, latency.

## Alignment algorithm
1. Align spans across traces by stable key: `(parent_path, kind, name, ordinal)`, refined by content hash. See [[06-trace-model]].
2. Classify each aligned pair: `unchanged | modified | added | removed | moved`.
3. For modified pairs, compute field-level deltas (structured JSON diff for attributes; semantic diff for prompts/text).

## Diff schema
```jsonc
{
  "diff_id": "01J...",
  "left_trace_id": "...", "right_trace_id": "...",
  "summary": { "added": 0, "removed": 0, "modified": 0, "moved": 0 },
  "span_diffs": [
    { "kind": "modified", "left_span_id": "...", "right_span_id": "...",
      "field_deltas": [ { "path": "attributes.params.temperature",
                          "left": 0.2, "right": 0.7 } ] }
  ],
  "outcome_delta": { "status": ["ok","error"], "cost_delta": 0.0012 }
}
```

## Semantic vs. literal
- Attributes/params: literal structured diff.
- Prompts/completions: literal diff + optional embedding-based semantic similarity (uses SCP Query port, never reimplements retrieval). See [[11-trust-boundaries]].

## Uses
- Regression framework (Phase 3): assert a trace matches a golden baseline within tolerances.
- RCA (Phase 5): diff a failing run against a known-good run to localize the divergence.

## Constraints
- Diff latency target < 500ms typical. See [[16-performance-targets]].
- Diffs are deterministic and reproducible.

See also: [[07-replay-model]], [[15-testing-strategy]].
