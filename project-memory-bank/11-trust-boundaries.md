# 11 — Trust Boundaries

## The bright line
Agent Recorder **owns observability & replayability**. SCP **owns knowledge, trust, retrieval, governance**. We integrate; we never reimplement.

## What SCP owns (never rebuild)
| SCP capability | Answers | Recorder's relationship |
|---|---|---|
| SCP Memory Engine | "What does the system know?" | Store **MemoryRef** (id+version) only. |
| SCP Trust Engine | "How much to believe it?" | Read trust scores via port; annotate spans. |
| SCP Query Engine | "What's semantically relevant?" | Use for semantic diff/RCA; never embed our own retrieval. |
| SCP Governance / PAIEOS | Policy & governance | Reference policy snapshots; do not author policy. |

## What Recorder owns
Execution traces, context snapshots, prompt lineage, tool traces, decision timelines, replay, diffing, RCA, execution observability, trace visualization.

## Integration via ports (external boundary — DECIDED)
SCP is an **external system**. No local SCP codebase is assumed. All access goes through:
- `ScpMemoryPort` — resolve/describe a memory ref (read-only).
- `ScpTrustPort` — fetch trust score for an entity.
- `ScpQueryPort` — semantic similarity for diff/RCA.

Default adapters are **stubs/no-ops** that record the reference without a live SCP. Real adapters bind when an SCP endpoint is configured.

## Rules
- Never duplicate memory lifecycle, trust scoring, semantic retrieval, or governance logic.
- Recorder data is additive to SCP; it does not mutate SCP state.
- Ports fail safe: if SCP is unavailable, recording still succeeds (refs stored, enrichment deferred).

See also: [[02-system-architecture]], [[05-domain-model]], [[10-security-model]].
