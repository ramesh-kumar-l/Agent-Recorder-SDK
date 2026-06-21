# 16 — Performance & Non-Functional Targets

## Performance budgets
| Metric | Target | Notes |
|---|---|---|
| Trace capture overhead | **< 5%** | vs. uninstrumented agent. Async/batched off hot path. |
| Replay latency | **< 200ms** | Reconstructive replay, typical trace. See [[07-replay-model]]. |
| Diff latency | **< 500ms** | Typical trace pair. See [[08-diff-model]]. |
| Ingest scale | **1M+ traces/day** | Via sampling + batched writes. See [[12-observability-model]]. |
| Availability (managed) | **99.99%** | Enterprise tier (Phase 7). |

## How capture stays under 5%
- Span construction is cheap (immutable dataclasses, no deep copies).
- Large payloads referenced by hash, not copied. See [[09-storage-model]].
- Persistence + export run async/batched; failures never block the agent.
- Sampling controls volume at scale.

## Security NFRs
- Encryption at rest (remote) + in transit (TLS).
- PII redaction before persistence. See [[10-security-model]].

## Privacy NFRs
- Retention controls + right-to-erasure (Phase 7).

## Compliance readiness (architecture, not certification)
- **SOC2** — audit logging, access controls, retention.
- **GDPR** — redaction, erasure, data minimization.
- **HIPAA-compatible** — encryption, access controls, no PHI in logs.

## Observability NFRs
- OpenTelemetry everywhere; self-metrics for overhead/drops/latency. See [[12-observability-model]].

## Measurement
- Every budget has a CI benchmark gate. See [[15-testing-strategy]]. Numbers tracked in `benchmarks/`.

See also: [[02-system-architecture]].
