# 05 — Domain Model

Immutable, pure, storage-agnostic. Names here are canonical across all files.

## Aggregates & entities
- **Trace** — root aggregate for one agent execution. Identity: `trace_id` (ULID). Append-only.
- **Span** — a unit of work within a trace (LLM call, tool call, decision, retrieval). Identity: `span_id`. Forms a tree via `parent_span_id`.
- **Decision** — an agent choice (route, tool selection, plan step) with rationale + alternatives considered.
- **ToolCall** — tool invocation: name, args, result, latency, error.
- **LlmCall** — model invocation: provider, model, messages, params, completion, tokens, cost.
- **ContextRef** — pointer to context fed into a step (prompt fragment, retrieved doc).
- **MemoryRef** — pointer into SCP Memory (id + version), never the memory itself. See [[11-trust-boundaries]].
- **Snapshot** — frozen context state (Phase 4).
- **Diff** — computed comparison between two traces/replays (Phase 3).
- **ReplaySession** — a replay run over a trace (Phase 2).

## Value objects
- `TraceId`, `SpanId` (ULID — sortable by time).
- `Timestamp` (UTC, ns precision).
- `TokenUsage` (prompt, completion, total).
- `Cost` (amount, currency, source).
- `Redaction` (field path, strategy, reason).
- `SchemaVersion`.
- `Status` (ok | error | cancelled | timeout).

## Span kinds
`llm | tool | retrieval | decision | memory | agent | custom`

## Invariants
1. A `Trace` is immutable once sealed; corrections create a new linked trace.
2. Every `Span` belongs to exactly one `Trace`; `parent_span_id` must exist within it.
3. All times are UTC; ordering by ULID is stable.
4. References (memory, context) store **ids + versions**, never owned copies of SCP-managed data.
5. Every entity carries `schema_version`.

## Ubiquitous language
- "Record" = produce a Trace. "Replay" = re-execute from a Trace. "Diff" = compare two Traces. "Snapshot" = freeze context. "RCA" = explain why a Trace ended as it did.

See also: [[06-trace-model]], [[02-system-architecture]].
