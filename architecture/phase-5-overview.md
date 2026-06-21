# Phase 5 — Root Cause Analysis (Architecture Overview)

RCA is the explainability layer: given a recorded `Trace`, produce an immutable
`RcaReport` that explains *why* the run ended as it did. It is pure,
deterministic, on-demand, and replay-assisted — it reuses the Phase 2
`ReplayEngine` and never mutates the source trace. See ADR-0007.

## Flow

```
ar.rca(trace_id)
      │
      ▼
RcaEngine.analyze(trace_id)
      │  TraceStore.get(trace_id)         # RcaError if missing
      ▼
RcaEngine.analyze_trace(trace)
      │
      ├─ ReplayEngine.replay_trace(trace) ──► ReplaySession   (timeline order)
      │
      ├─ select_root_cause(ordered)       ──► RootCause | None (earliest failure)
      ├─ collect_findings(ordered)        ──► span-level Findings (anomaly rules)
      ├─ trace_findings(trace)            ──► trace-level Findings
      └─ _decision_path(ordered, rc)      ──► DecisionStep[] (failure flagged)
                         │
                         ▼
                    RcaReport (immutable)
```

## Module layout (all < 300 lines)

| File | Responsibility |
|------|----------------|
| `domain/rca.py` | `RcaReport`, `RootCause`, `DecisionStep`, `Finding`, `Severity` (frozen) |
| `application/rca/findings.py` | the anomaly/failure rule library + root-cause selection |
| `application/rca/engine.py` | orchestration: load → replay → analyse → assemble report |
| `serialization/rca_codec.py` | `RcaReport` ↔ dict, exact round-trip |
| `application/config.py` | `build_rca_engine` composition root |
| `api/facade.py` | `ar.rca(trace_id)` |
| `cli/main.py` | `agent-recorder rca <trace_id>` |

## Finding rules (conservative, deterministic)

| code | severity | fires when |
|------|----------|-----------|
| `span_error` | error / critical (agent) | span status `error` or carries `ErrorInfo` |
| `timeout` | error | span status `timeout` |
| `cancelled` | warning | span status `cancelled` |
| `empty_retrieval` | warning | retrieval span ok but `result_count == 0` / empty results |
| `recovered_errors` | info | trace ok despite ≥1 failing span |
| `no_output` | info | trace ok but produced no output |

No invented thresholds (no "slow"/"expensive" rules without a defined budget).

## Invariants
1. `RcaReport` is immutable; analysis never mutates the source trace.
2. Root cause = earliest failing span in timeline order (temporal, not semantic).
3. Findings keep timeline order, then trace-level findings — stable & byte-stable.
4. Determinism via injected `Clock`/`IdGen` (frozen → byte-identical report).
5. No new persistence; reports recompute on demand and serialize exactly.
6. RCA never reimplements SCP reasoning (trust boundary, 11-trust-boundaries.md).

See also: [[07-replay-model]], [[05-domain-model]], ADR-0007.
