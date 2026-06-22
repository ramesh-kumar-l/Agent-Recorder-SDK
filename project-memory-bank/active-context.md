# Active Context

_The compressed "save state." Read this first on resume, after the numbered
memory-bank files. Update before ending any major feature._

_Last updated: 2026-06-22 — Phase 9 Multi-Tenant SaaS: COMPLETE. 293 tests green._

## Where we are
**Phase 9 — Multi-Tenant SaaS / Production Ops: COMPLETE.** Tenant isolation
(TenantRoutingStore, X-Tenant-Id header), rate limiting (token bucket, 429),
Prometheus /metrics endpoint, W3C distributed trace correlation, and Helm/k8s
manifests all implemented, tested, and verified. 293 tests pass; ruff clean;
mypy --strict clean (115 source files). **All 9 phases are now complete.**

Prior: **Phase 7 — Enterprise: COMPLETE.** RBAC, retention/erasure, Postgres/S3
adapters, encryption-at-rest, audit trail, and compliance export. 188 tests.

Prior: **Phase 6 — Visualization Platform: COMPLETE.** Read-only HTTP API
(stdlib `http.server`, zero deps) + dark-first TS/React UI (8 screens). Tests
confirmed green: 123 passed before Phase 7. See ADR-0008.

## What exists now (Phase 8 additions)

### Storage Performance (`sdk/agent_recorder/adapters/storage/`)
- `connection_pool.py` — `SimpleConnectionPool` (queue.Queue, size configurable);
  `_PooledConnection` proxy (close → return to pool, not destroy); thread-safe;
  `pooled_sqlite_store()` / `pooled_postgres_store()` factories; `Config.pool_size`
- `buffered_trace_store.py` — `BufferedTraceStore` (ThreadPoolExecutor); `put()`
  non-blocking; reads synchronous; `flush(timeout)` / `close()` / context manager;
  `Config.write_buffer_workers`

### Propagation (`sdk/agent_recorder/adapters/propagation/`)
- `w3c.py` — `encode(ctx)`, `decode(header)`, `inject(carrier, trace_id, parent_id)`,
  `extract(carrier)` — W3C TraceContext propagation (traceparent header)

### Domain (`sdk/agent_recorder/domain/`)
- `trace_context.py` — `TraceContext` frozen dataclass (trace_id: str 32 hex,
  parent_id: str 16 hex, flags: int); `sampled` property; `with_sampled()`;
  validates format in `__post_init__`

### Export (`sdk/agent_recorder/adapters/export/`)
- `otel_exporter.py` — `OtelExporter` (stdlib urllib only); OTLP/HTTP JSON POST;
  ULID→OTel IDs via SHA-256 (16 bytes trace, 8 bytes span); SpanKind mapping
  (LLM/TOOL/RETRIEVAL→CLIENT, AGENT→SERVER, others→INTERNAL); `_build_otlp_payload`

### Config extensions
- `Config.pool_size: int = 0` — >0 enables pooling for sqlite/postgres
- `Config.write_buffer_workers: int = 0` — >0 enables async write path
- `Config.otel_endpoint: str = ""` — OTLP/HTTP endpoint
- `Config.otel_service_name: str = "agent-recorder"` — OTel resource name
- `"otlp-json"` added to `_EXPORTERS` set

### Tests (57 new, 245 total)
- `tests/unit/test_connection_pool.py` — 10 tests (pool lifecycle, thread safety,
  pooled_sqlite integration, pooled_postgres dep error)
- `tests/unit/test_buffered_store.py` — 13 tests (async put, reads sync, flush,
  context manager, validation)
- `tests/unit/test_trace_context.py` — 24 tests (TraceContext validation,
  encode/decode/inject/extract, roundtrips, edge cases)
- `tests/unit/test_otel_exporter.py` — 20 tests (attr types, span kind/status
  mapping, ID conversion, payload structure, live HTTP round-trip)

## What existed before (Phase 7 additions)

### Domain (`sdk/agent_recorder/domain/`)
- `rbac.py` — `Permission` enum, `Role`, `Principal`, built-in roles
  (`VIEWER`/`ANALYST`/`ADMIN`), `role_by_name()`
- `audit.py` — `AuditEvent` (frozen dataclass)
- `retention.py` — `RetentionPolicy`, `RetentionResult`
- `errors.py` — `AuthenticationError`, `AuthorizationError`,
  `EncryptionError`, `DependencyError` (subclass of `ConfigurationError`)

### Ports (`sdk/agent_recorder/ports/`)
- `auth.py` — `AuthProvider` Protocol
- `audit_sink.py` — `AuditSink` Protocol
- `encryptor.py` — `Encryptor` Protocol

### Adapters
- `adapters/crypto/null_encryptor.py` — zero-dep identity pass-through
- `adapters/crypto/fernet_encryptor.py` — AES-128-CBC+HMAC-SHA256 via
  `cryptography` optional extra (lazy import → `DependencyError` if absent)
- `adapters/storage/encrypting_serializer.py` — decorator over any `Serializer`
- `adapters/storage/sql_dialect.py` — `SQLITE` / `POSTGRES` dialects
- `adapters/storage/sql_trace_store.py` — DB-API 2.0 `SqlTraceStore`;
  `sqlite_store()` (stdlib) + `postgres_store()` (lazy psycopg)
- `adapters/storage/s3_blob_store.py` — content-addressed `S3BlobStore`
  (`ObjectClient` Protocol; lazy boto3)
- `adapters/auth/static_token_provider.py` — constant-time token auth
- `adapters/audit/jsonl_audit_sink.py` — append-only JSONL, thread-locked

### Application
- `application/security/authorizer.py` — `Authorizer.require()`
- `application/security/audit_log.py` — `AuditLogger` (swallows sink failure)
- `application/retention/service.py` — `RetentionService` (sweep + erase)
- `application/compliance/export.py` — `ComplianceExporter` (zip bundle)
- `application/enterprise.py` — enterprise composition root
- `application/config.py` — extended with `dsn`, `encryption`, `auth_*`,
  `retention_*`, `audit_enabled`; `_build_trace_store` / `_build_serializer` /
  `_build_encryptor` helpers

### Server (`sdk/agent_recorder/server/`)
- `auth.py` — `Route` dataclass, `extract_bearer()`
- `admin_handlers.py` — erase, retention sweep, compliance export, audit read
- `routes.py` — `ROUTE_TABLE` (12 routes, permission-annotated)
- `app.py` — rewritten router (`_BY_METHOD` compiled table); RBAC-enforced

### CLI
- 5 new subcommands: `erase`, `retention-sweep`, `compliance-export`, `audit`,
  `keygen`

### pyproject.toml
- New optional extras: `[encryption]`, `[postgres]`, `[s3]`, `[enterprise]`

### Tests (65 new, 188 total)
- `tests/unit/test_enterprise.py` — 33 unit tests
- `tests/unit/test_sql_store.py` — 9 sqlite tests
- `tests/unit/test_s3_store.py` — 9 S3 fake-client tests
- `tests/integration/test_rbac_api.py` — 14 live-server RBAC tests

## Decisions locked
- Encryption at `Serializer` layer (EncryptingSerializer) → composes with all
  store backends without changing them.
- Optional extras are lazy-imported; `DependencyError` (not `ImportError`) on
  missing install. Core SDK never requires them.
- `anonymous = Principal("anonymous", (ADMIN,))` when auth off → Phase 6
  backward compat (all routes open; identical behavior).
- Fresh DB connection per operation (correct under threaded server);
  connection pooling deferred.
- Phase 7 composition in separate `enterprise.py` (mirrors `config.py`).

## What exists now (Phase 9 additions)

### Multi-Tenant (`sdk/agent_recorder/adapters/multi_tenant/`)
- `routing_store.py` — `TenantRoutingStore` (thread-local `activate(tenant_id)`;
  per-tenant store factories; double-checked lock; `tenants()` list);
  `make_local_json_routing_store(base_path)` / `make_default_activated_store()`

### Rate Limiting (`sdk/agent_recorder/adapters/rate_limit/`)
- `token_bucket.py` — `_Bucket` (stdlib time.monotonic, O(1));
  `TokenBucketRateLimiter` (lazy per-principal buckets, thread-safe)

### Metrics (`sdk/agent_recorder/adapters/metrics/`)
- `registry.py` — `MetricsRegistry` (counters + gauges; thread-safe RLock;
  `render()` → Prometheus text format); `_metric_line()` helper

### Server additions
- `server/metrics_handler.py` — `/metrics` public handler (text/plain response)
- `server/routes.py` — `/metrics` route (no permission required)
- `server/app.py` — rate limit middleware (429 + Retry-After); tenant activation
  (X-Tenant-Id → routing_store.activate); W3C traceparent extraction + X-Trace-Id
  response header; metrics tracking per request; text/plain /metrics response

### Domain / Ports
- `domain/tenant.py` — `TenantId` alias + `validate_tenant_id()`; `DEFAULT_TENANT`
- `ports/rate_limiter.py` — `RateLimiter` Protocol (runtime_checkable)

### Config extensions
- `Config.multi_tenant_enabled: bool = False`
- `Config.rate_limit_rps: float = 0.0` — >0 enables token bucket
- `Config.metrics_enabled: bool = True` — expose /metrics

### k8s + Helm
- `deploy/k8s/` — Deployment (non-root, probes, Prometheus annotations),
  Service, ConfigMap, PVC
- `deploy/helm/` — Chart.yaml, values.yaml, templates/ (deployment, service,
  configmap, _helpers.tpl)

### Tests (48 new, 293 total)
- `tests/unit/test_tenant_store.py` — 11 tests
- `tests/unit/test_rate_limiter.py` — 11 tests
- `tests/unit/test_metrics.py` — 15 tests
- `tests/integration/test_multi_tenant_api.py` — 11 live-server tests

## What's next
**All 9 phases are complete.** No further phases planned.

## How to run
```bash
uv pip install -e ".[dev]"
uv run ruff check sdk tests && uv run mypy --strict && uv run pytest
# With encryption:
uv pip install -e ".[encryption]"
AGENT_RECORDER_ENCRYPTION_KEY=$(agent-recorder keygen) agent-recorder-server
# With connection pooling + async writes + OTel:
python -c "
import agent_recorder as ar
ar.configure(store='sqlite', pool_size=4, write_buffer_workers=2,
             export=['json','otlp-json'], otel_endpoint='http://localhost:4318/v1/traces')
"
```

## Open items / debt
- FernetEncryptor test is `--strict` clean but `cryptography` not in PATH
  in CI without `[dev]`; the test calls `generate_key()` which will skip if
  the lazy import raises (no explicit `pytest.importorskip` yet).
- `instrument()` is a logged no-op until vendor auto-instrumentation.
- Replay `live` mode guarded (ADR-0004).
- Blob offloading not wired into default record path.
- Benchmark gates: capture < 50µs; replay < 200ms; diff < 500ms.
- `BufferedTraceStore.close()` not automatically called on process exit; user
  must call explicitly (or use as context manager) to drain pending writes.
- W3C `tracestate` header is parsed through (round-trip safe) but not emitted
  on `inject()` — multi-vendor baggage deferred to Phase 9.
- OTel exporter exports spans in trace order; parent→child link set via
  `parentSpanId` but no explicit OTel link objects (single parent model only).

See also: [[implementation-status]], [[04-roadmap]], [[11-trust-boundaries]].
