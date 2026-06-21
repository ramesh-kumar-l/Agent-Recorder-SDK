# 02 — System Architecture

## Style
- **Hexagonal Architecture (Ports & Adapters)**
- **Domain-Driven Design**
- **Immutable domain models**
- **Explicit contracts**

## Hard rules
- No framework leakage into the domain.
- No circular dependencies.
- No shared mutable state.
- All integrations behind interfaces (ports).
- Domain logic independent of storage, transport, and model vendors.

## Stack (decided)
- **SDK core**: Python (3.10+). Hexagonal, DDD, async-friendly.
- **Frontend**: TypeScript + React (Phase 6 visualization platform). See [[14-ui-design-system]].
- **SCP**: external system, integrated only via ports. No local coupling. See [[11-trust-boundaries]].

## Layered view
```
+------------------------------------------------------------------+
|  Adapters (driving):  @record decorator, middleware, callbacks,  |
|                       OpenAI/Anthropic/Gemini/LangGraph/CrewAI/  |
|                       LlamaIndex hooks, CLI, HTTP API            |
+------------------------------------------------------------------+
|  Application (use cases): RecordExecution, ReplayTrace,          |
|                           DiffTraces, SnapshotContext, RunRCA    |
+------------------------------------------------------------------+
|  Domain (pure):  Trace, Span, Decision, ToolCall, ContextRef,    |
|                  Snapshot, Diff, ReplaySession  (immutable)      |
+------------------------------------------------------------------+
|  Ports (interfaces): TraceStore, SnapshotStore, Clock, IdGen,    |
|                      Redactor, Serializer, ScpMemoryPort,        |
|                      ScpTrustPort, ScpQueryPort, Exporter        |
+------------------------------------------------------------------+
|  Adapters (driven): LocalJSONStore, SQLiteStore, S3Store,        |
|                     OTelExporter, SCP*Adapter, FileSerializer    |
+------------------------------------------------------------------+
```

## Module map (sdk/)
```
sdk/agent_recorder/
  domain/        # immutable models, value objects, no I/O
  application/   # use cases orchestrating ports
  ports/         # abstract interfaces
  adapters/
    capture/     # vendor integrations (driving)
    storage/     # store implementations (driven)
    export/      # JSON / OTel exporters
    scp/         # SCP memory/trust/query adapters (stubs by default)
  api/           # public facade: record(), replay(), diff()
  cli/           # `agent-recorder` command
```

## Data flow (Phase 1)
1. Driving adapter intercepts an agent execution.
2. Application `RecordExecution` builds immutable `Trace`/`Span` objects.
3. `Redactor` port applies PII redaction. See [[10-security-model]].
4. `TraceStore` port persists. See [[09-storage-model]].
5. `Exporter` emits JSON / OTel. See [[12-observability-model]].

## Cross-phase invariants
- Traces are append-only and content-addressable where possible.
- Every artifact carries a schema version. See [[06-trace-model]].
- Capture overhead budget < 5%. See [[16-performance-targets]].

See also: [[05-domain-model]], [[13-api-contracts]].
