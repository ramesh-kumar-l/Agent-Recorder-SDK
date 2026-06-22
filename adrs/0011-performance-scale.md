# ADR-0011 — Performance & Scale

- Status: Accepted
- Date: 2026-06-22
- Phase: 8

## Context
Phase 7 shipped a production-correct but single-threaded write path: every
`Recorder.finalize()` call blocks the calling thread while serializing,
redacting, and persisting the trace. Under high-throughput agents (many parallel
tool calls), this adds measurable latency to every agent turn. Additionally, the
`SqlTraceStore` opens a fresh DB-API 2.0 connection per operation, which is safe
but wastes TCP handshake and TLS overhead for remote Postgres. Finally, agent
systems operate inside distributed observability ecosystems (Jaeger, Tempo,
Datadog) via the W3C TraceContext standard; without propagation support the
recorder is a black box from outside.

## Decisions

### 1. Async write path via `BufferedTraceStore`
Apply the decorator pattern used in Phase 7 for `EncryptingSerializer`: a
`BufferedTraceStore` wraps any `TraceStore` and submits `put()` calls to a
`concurrent.futures.ThreadPoolExecutor`, returning immediately to the caller.
Reads (`get`, `list_ids`, `delete`) are always synchronous — only the write hot
path is buffered. `flush(timeout)` drains pending futures; `close()` shuts down
the executor gracefully.

**Rejected alternative:** asyncio. The SDK and server are synchronous by design
(ADR-0001, ADR-0008). Introducing `async/await` here would require the Recorder
to know whether it is being used from a sync or async context, doubling the
interface surface.

### 2. Connection pooling via `SimpleConnectionPool`
A thread-safe `queue.Queue`-backed pool of DB-API 2.0 connections. The pool
implements the `Connect = Callable[[], Any]` protocol already used by
`SqlTraceStore`, so the store is completely unaware of pooling. A
`_PooledConnection` proxy forwards `cursor()`, `commit()`, and `rollback()` to
the underlying raw connection, but overrides `close()` to return the connection
to the pool rather than destroying it. On pool exhaustion (all connections
checked out) the acquire blocks for up to 30 s before raising `queue.Empty`.

**Rejected alternative:** third-party pooler (SQLAlchemy pool, pgbouncer
sidecar). Zero new runtime deps (ADR-0001); the stdlib `queue.Queue` is sufficient
for the threaded HTTP server's concurrency level.

### 3. W3C TraceContext propagation
`TraceContext` (frozen dataclass) + `W3cCodec.encode()`/`.decode()` implement
the `traceparent` header format (version `00`). Two utility functions,
`inject(carrier, trace_id, parent_id)` and `extract(carrier)`, follow the OTel
Propagator API shape without importing OTel. The server's `app.py` extracts the
upstream context from request headers and attaches it to the audit event; agents
can call `inject()` before outbound HTTP calls.

**Scope boundary:** `tracestate` multi-vendor header is parsed but not generated
(round-trip safe). Vendor-specific baggage is out of scope.

### 4. OpenTelemetry bridge via `OtelExporter` (stdlib, zero-dep)
Converts `Trace` + `Span` objects to the OTLP/HTTP JSON format
(`application/json` POST to `/v1/traces`) using only stdlib `urllib.request`,
`hashlib`, `base64`, and `json`. No `opentelemetry-sdk` import required.
ULID trace/span IDs are mapped to OTel's 128-bit / 64-bit IDs via SHA-256
(first 16/8 bytes), preserving uniqueness. SpanKind maps: `llm`/`tool`/
`retrieval` → CLIENT (3); `agent` → SERVER (5); others → INTERNAL (1).

**Rejected alternative:** lazy-import the OTel Python SDK. The SDK would give
`ResourceSpan` objects for free but adds ~40 MB of transitive deps and requires
configuring an OTel `TracerProvider` — a significant coupling for what is
essentially a JSON serialization step. The OTLP/JSON wire format is stable and
specification-backed.

## Consequences
- `BufferedTraceStore` adds a `flush()`/`close()` lifecycle that callers must
  call on shutdown. The `build_recorder` composition root automatically wraps the
  store when `write_buffer_workers > 0`.
- Connection pooling changes the connection lifecycle: connections are reused
  across requests. On connection error the pool creates a fresh replacement.
- W3C propagation is opt-in at the call site; no automatic context propagation
  (that would require thread-local or context-var magic — deferred).
- The OtelExporter silences export errors via the Recorder's `on_error` hook
  (consistent with all exporters since Phase 1).
