# 06 — Trace Model

The on-the-wire / on-disk representation of an execution. Phase 1 core artifact.

## Conceptual schema (v1)
```jsonc
{
  "schema_version": "1.0",
  "trace_id": "01J...",            // ULID
  "name": "support-agent.run",
  "started_at": "2026-06-21T...Z",
  "ended_at": "2026-06-21T...Z",
  "status": "ok",                  // ok|error|cancelled|timeout
  "input": { "user_input": "..." },
  "output": { "response": "..." },
  "metadata": { "env": "prod", "agent_version": "1.4.0", "tags": [] },
  "attributes": { "session_id": "...", "user_id": "<redacted>" },
  "spans": [ /* Span[] */ ],
  "redactions": [ /* Redaction[] */ ],
  "totals": { "tokens": {...}, "cost": {...}, "duration_ms": 0 }
}
```

## Span schema (v1)
```jsonc
{
  "span_id": "01J...",
  "parent_span_id": "01J... | null",
  "kind": "llm|tool|retrieval|decision|memory|agent|custom",
  "name": "openai.chat.completions",
  "started_at": "...", "ended_at": "...",
  "status": "ok",
  "attributes": { /* kind-specific */ },
  "events": [ { "ts": "...", "name": "...", "data": {} } ],
  "error": { "type": "...", "message": "...", "stack": "..." } // nullable
}
```

### Kind-specific attributes
- **llm**: `provider, model, params, messages_ref, completion_ref, token_usage, cost, finish_reason`.
- **tool**: `tool_name, args_ref, result_ref, latency_ms`.
- **retrieval**: `query_ref, source, result_ids, scores`.
- **decision**: `decision_type, chosen, alternatives[], rationale`.
- **memory**: `scp_memory_id, version, operation` (read/write ref only).

## Design rules
- **Large payloads are referenced, not inlined** by default (`*_ref` → blob store) to keep traces light; inline is opt-in. See [[09-storage-model]].
- **Append-only**: spans are added during capture, sealed at trace end.
- **Versioned**: `schema_version` gates all parsing; migrations are forward-only.
- **Redaction is recorded**: every redacted field has a `Redaction` entry. See [[10-security-model]].
- **OTel-compatible**: span shape maps cleanly to OpenTelemetry spans. See [[12-observability-model]].

## Serialization
- Canonical: JSON (export + interchange). Optional compact binary later.
- Deterministic key ordering for content hashing → enables dedup + diff. See [[08-diff-model]].

See also: [[05-domain-model]], [[13-api-contracts]].
