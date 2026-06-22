# Implementation Status

_Compressed save-state of what is built vs. pending, with per-phase exit
criteria. Update this before ending any major feature._

_Last updated: 2026-06-22 — Phase 7 Enterprise complete. 188 tests green._

## Legend
✅ done · 🟡 in progress · ⏭️ not started (gated)

## Phase 1 — Execution Recording ✅
Capture complete execution traces to local storage with redaction and export.

**Built:**
- Pure domain: `Trace`, `Span`, value objects, ULID ids, schema version, errors
  (immutable, zero-dep). `sdk/agent_recorder/domain/`
- Ports: `Clock`, `IdGen`, `TraceStore`, `BlobStore`, `Serializer`, `Exporter`,
  `Redactor`, `ScpMemory/Trust/Query`. `sdk/agent_recorder/ports/`
- Serialization: domain↔JSON with ns-precise timestamps, deterministic
  canonical bytes (hash/diff-ready). `serialization/`
- Redaction (before persistence): field-name + value detectors (email, api_key,
  …), strategies drop/mask/hash/tokenize, audited `Redaction` records. `redaction/`
- Adapters: `SystemClock`, `UlidIdGen` (monotonic, thread-safe),
  `JsonSerializer`, `LocalJSONStore` (atomic writes), `LocalBlobStore`
  (content-addressed), `JsonExporter`, stub SCP adapters. `adapters/`
- Application: `Config` + `build_recorder` composition root, capture builders,
  `Recorder` (RecordExecution; sampling, totals roll-up, fail-safe finalize).
- Public API: `ar.record / record_fn / configure / get_trace / list_traces /
  export`; `instrument()` safe no-op (Phase 1+). CLI: `list / show / export`.
- Tests (56, all green): unit, property (hypothesis), integration, CLI,
  capture-overhead benchmark. Quality: `ruff` clean, `mypy --strict` clean.
- Docs: ADR-0001/0002/0003, `architecture/phase-1-overview.md`, README,
  `examples/quickstart.py`, CI workflow.

**Exit criteria — all met:**
- [x] Record a trivial agent run → JSON trace on disk.
- [x] Immutable, schema-versioned Trace/Span; exact JSON round-trip (property-tested).
- [x] PII redaction runs before persistence; redactions audited.
- [x] SDK never crashes host (store-failure test passes).
- [x] Capture overhead < 5% (per-span ≈ 7µs → 0.7% of a 1ms step; gated in CI).
- [x] CLI list/show/export; example + golden demo run.
- [x] ruff + mypy(strict) + full pytest green; repo releasable.

## Phase 2 — Replay Engine ✅
Deterministic reconstruction & playback of a recorded trace.

**Built:**
- Pure domain: `ReplaySession`, `ReplayStep`, `ReplayResult`, `ReplayMode`
  (immutable, frozen). `sdk/agent_recorder/domain/replay.py`
- Use case: `ReplayEngine` (`replay(trace_id, mode)` / `replay_trace`),
  deterministic timeline ordering, state-folding reducer, `ReplayCursor`
  step-through (`next/prev/goto/state`). `application/replay/`
- Serialization: `replay_codec` (session↔dict, exact round-trip).
- Wiring: `build_replay_engine` composition root; `ar.replay` / `ar.replay_cursor`
  public API; `agent-recorder replay` CLI.
- Tests (+19, 75 total green): unit, integration (record→replay), property-based
  determinism harness (byte-stable), latency benchmark. ruff + mypy(strict) clean.
- Docs: ADR-0004, `architecture/phase-2-overview.md`, `examples/replay_demo.py`.

**Exit criteria — all met:**
- [x] `ReplaySession` model + `replay(trace_id, mode)` API.
- [x] Reconstructive replay rebuilds the timeline from a stored trace.
- [x] Determinism harness: same trace + frozen Clock/IdGen → byte-identical session.
- [x] Replay < 200ms on a 50-span reference trace (gated benchmark).
- [x] `agent-recorder replay` CLI; example runs.
- [x] Replay never mutates the source trace (property-tested).
- Note: `live` re-execution modeled but guarded (needs agent code + vendor mocks).

## Phase 3 — Diff Engine ✅
Trace comparison & regression framework.

**Built:**
- Pure domain: `TraceDiff`, `SpanDiff`, `FieldDelta`, `DiffSummary`,
  `OutcomeDelta`, `ChangeKind` (immutable, frozen). `domain/diff.py`
- Use case: `DiffEngine` (`diff(left_id, right_id)` / `diff_traces`); structural
  alignment by `(parent_path, kind, name, ordinal)`, content-hash move detection,
  flattened field deltas, outcome delta. `application/diff/`
  (`signature`/`alignment`/`engine`).
- Serialization: `diff_codec` (diff↔dict, exact round-trip).
- Wiring: `build_diff_engine` composition root; `ar.diff` public API;
  `agent-recorder diff <left> <right>` CLI.
- Tests (+16, 91 total green): unit (5-way classification, field deltas, outcome,
  no-mutation, codec, missing-trace), integration (record→diff, facade),
  property-based determinism harness (byte-stable; `diff(a,a)` clean), latency
  benchmark, golden regression harness (committed baseline + drift detection).
- Docs: ADR-0005, `architecture/phase-3-overview.md`, `examples/diff_demo.py`.

**Exit criteria — all met:**
- [x] Span alignment by (parent_path, kind, name, ordinal) + content hash.
- [x] Classify each span unchanged/modified/added/removed/moved.
- [x] `TraceDiff` model + `diff(a, b)` API (and facade + CLI).
- [x] Diff < 500ms on a 50-span reference pair (gated benchmark).
- [x] Golden regression harness (baseline fixture; detects drift).
- [x] Deterministic, byte-stable; never mutates sources; ruff + mypy(strict) green.
- Note: prompt/text *semantic* similarity (SCP Query port) deferred; literal
  structural diff only — never reimplements retrieval.

## Phase 4 — Context Snapshot Engine ✅
Capture the agent's context state (*what the agent saw*) as immutable, redacted,
persisted snapshots.

**Built:**
- Pure domain: `Snapshot`, `SnapshotScope`, `PromptContext`, `PromptMessage`,
  `MemoryRef`, `PolicyRef`, `ToolSpec` (immutable, frozen). `domain/snapshot.py`
- New driven port: `SnapshotStore` + `LocalSnapshotStore` adapter (atomic JSON,
  one file per snapshot under `<root>/snapshots/`, ULID newest-first).
  `ports/snapshot_store.py`, `adapters/storage/local_snapshot_store.py`
- Use case: `SnapshotEngine` (`capture(scope, prompt/memory_refs/policy/tools/
  env/trace_id)`; redact-before-persist; memory/policy stored as references
  only). `application/snapshot/engine.py`
- Serialization: `snapshot_codec` (snapshot↔dict, exact round-trip).
- Wiring: `build_snapshot_engine` composition root; `ar.snapshot` /
  `ar.get_snapshot` / `ar.list_snapshots` public API; `agent-recorder snapshots`
  (list) + `agent-recorder snapshot <id>` (show) CLI.
- Tests (+14, 105 total green): unit (5-scope capture, populated_scopes,
  reference-only memory/policy, prompt+env PII redaction, codec round-trip,
  store list/delete, missing-get, no-mutation), integration (facade round-trip +
  redaction), property-based determinism harness (byte-stable + exact round-trip).
- Docs: ADR-0006, `architecture/phase-4-overview.md`, `examples/snapshot_demo.py`.

**Exit criteria — all met:**
- [x] `Snapshot` of prompt / memory-ref / policy / tool-registry / env.
- [x] `SnapshotStore` port + local adapter (atomic, newest-first).
- [x] `snapshot(scope)` API (and `get_snapshot`/`list_snapshots` + CLI).
- [x] PII redacted before persistence; redactions audited.
- [x] Memory & policy stored as references only (trust boundary honoured).
- [x] Deterministic, byte-stable, exact round-trip; ruff + mypy(strict) green.
- Note: snapshot capture surfaces typed errors (explicit op, not the fail-safe
  hot path); no latency gate in scope (ADR-0006).

## Phase 5 — Root Cause Analysis ✅
Explain *why* a recorded trace ended as it did (replay-assisted).

**Built:**
- Pure domain: `RcaReport`, `RootCause`, `DecisionStep`, `Finding`, `Severity`
  (immutable, frozen). `domain/rca.py`
- Use case: `RcaEngine` (`analyze(trace_id)` / `analyze_trace`) — loads a trace,
  reconstructs it via the Phase 2 `ReplayEngine` (replay-assisted), selects the
  earliest failing span as root cause, builds the decision path (failure
  flagged), runs the finding-rule library. `application/rca/engine.py`
- Anomaly/failure rule library (independent, pure, no invented thresholds):
  span errors, timeouts, cancellations, empty retrievals, recovered errors,
  missing output. `application/rca/findings.py`
- Serialization: `rca_codec` (report↔dict, exact round-trip).
- Wiring: `build_rca_engine` composition root; `ar.rca(trace_id)` public API;
  `agent-recorder rca <trace_id>` CLI.
- Tests (+15, 120 total green): unit (clean/failed outcomes, earliest-failure
  root cause, timeout/cancel/empty-retrieval/recovered/no-output findings,
  agent-critical, no-mutation, missing-trace, codec), integration (facade
  record→rca for failing & clean runs), property determinism harness (byte-stable
  + exact round-trip). ruff + mypy(strict) clean.
- Docs: ADR-0007, `architecture/phase-5-overview.md`, `examples/rca_demo.py`.

**Exit criteria — all met:**
- [x] Failure & decision-path explanation (`RcaReport` with `decision_path` +
      `root_cause`, failure step flagged).
- [x] Anomaly detection (conservative deterministic finding rules).
- [x] `RcaReport` model + `rca(trace_id)` API (and facade + CLI).
- [x] Replay-assisted debugging (reconstructs via `ReplayEngine`).
- [x] Deterministic, byte-stable, exact round-trip; never mutates source trace;
      ruff + mypy(strict) green.
- Note: root cause is temporal (earliest failing span), not semantic causal
  inference; performance/cost anomalies deferred until a budget exists (ADR-0007).

## Phase 6 — Visualization Platform 🟡 (built; full test runners pending a clean shell)
Read-only HTTP API + dark-first TS/React UI over the Phase 1–5 use cases. The
web tier holds **no business logic** (routes call engines + existing codecs).

**Built:**
- HTTP API (pure stdlib `http.server`, zero new runtime deps — ADR-0008):
  `agent_recorder/server/` = `handlers.py` (ApiContext + one handler per use
  case + ROUTES table), `app.py` (regex router, CORS, error→status mapping,
  never crashes), `__init__.py`, `__main__.py`. Endpoints: `GET /api/health`,
  `/traces`, `/traces/{id}`, `/traces/{id}/replay`, `/traces/{id}/rca`,
  `/diff?left=&right=`, `/snapshots`, `/snapshots/{id}`. `ReplayError`/
  `DiffError`/`RcaError`→404, `ValueError`→400, else→500. Console script
  `agent-recorder-server` + `python -m agent_recorder.server`.
- React UI (`frontend/`, Vite + TS strict): 8 screens (Trace Explorer, Timeline
  waterfall, Replay step-through, Context Inspector, Decision Graph with RCA
  root cause flagged, Diff, Root Cause, Settings), dark design tokens, tiny
  `useApi` hook + typed `api` client, shared components (Layout/StatusBadge/
  States/JsonView/TracePicker). Vite dev-proxies `/api`→:8787.
- Tests written: Python `tests/integration/test_server_api.py` (handler contract
  for every use case + live-server socket round trip: routing, CORS, 404/400);
  frontend vitest (`src/test/`: api client unwrap/error/network, StatusBadge,
  TraceExplorer rows + empty) + Playwright `e2e/app.spec.ts` (8-screen shell,
  explorer→timeline nav, settings health). Seed helper `scripts/seed_store.py`.
- Docs: ADR-0008, `architecture/phase-6-overview.md`, `frontend/README.md`,
  README Visualization section.

**Verified this session:** ruff clean; mypy --strict clean (71 source files,
incl. `server/`); handler logic + full live HTTP round trip (health/CORS/traces/
rca/snapshots/404/400 + clean server shutdown) via standalone Python smoke
scripts. **Not yet run to completion here:** `pytest` (the sandbox's pytest
runner wedged mid-session — plain Python works, pytest hangs; the full suite was
green earlier this session) and `npm test`/`npm run e2e` (need `npm install`).
Re-run in a fresh shell: `uv run pytest`; `cd frontend && npm install && npm run
typecheck && npm test && npm run e2e` (e2e needs the API on :8787 + seeded store).

**Exit criteria:**
- [x] HTTP API over existing use cases (read-only; engine+codec only).
- [x] TS/React dark-first UI; 8 screens.
- [x] vitest + Playwright suites authored.
- [~] Full `pytest` + `npm test`/`e2e` green — pending a clean shell (see above).

## Phase 7 — Enterprise ✅
RBAC, multi-user, retention/erasure, Postgres/S3 adapters, encryption-at-rest,
compliance exports, and audit trail.

**Built:**
- Domain: `Permission`, `Role`, `Principal`, built-in roles (VIEWER/ANALYST/ADMIN),
  `AuditEvent`, `RetentionPolicy/Result`, 4 new error types.
- Ports: `AuthProvider`, `AuditSink`, `Encryptor` protocols.
- Adapters: `NullEncryptor` (default, zero-dep), `FernetEncryptor` (AES-128-CBC,
  lazy `cryptography`), `EncryptingSerializer` (composes with any store),
  `SqlTraceStore` (DB-API 2.0 with SQLite + Postgres dialects), `S3BlobStore`
  (content-addressed, lazy `boto3`), `StaticTokenAuthProvider` (constant-time
  hmac), `JsonlAuditSink` (append-only JSONL, thread-locked).
- Application: `Authorizer`, `AuditLogger` (sink-failure-tolerant), `RetentionService`
  (sweep + erase), `ComplianceExporter` (zip bundle), `enterprise.py` composition root.
- HTTP: `Route` dataclass, `ROUTE_TABLE` (12 routes), `admin_handlers`, full
  RBAC-enforced router in `app.py`. Auth-off compat: anonymous = ADMIN.
- CLI: `erase`, `retention-sweep`, `compliance-export`, `audit`, `keygen`.
- `pyproject.toml`: optional extras `[encryption]`, `[postgres]`, `[s3]`, `[enterprise]`.
- Tests (65 new, 188 total green): 33 unit + 9 sqlite + 9 S3 + 14 RBAC live-server.
- ruff clean; mypy --strict clean (100 source files).

**Exit criteria — all met:**
- [x] RBAC: `Permission`/`Role`/`Principal`; 3 built-in roles; `Authorizer`.
- [x] Retention/erasure: `RetentionService.sweep()` + `erase_trace()`.
- [x] Postgres adapter: `SqlTraceStore` (sqlite + postgres dialect), lazy psycopg.
- [x] S3 adapter: `S3BlobStore` with `ObjectClient` Protocol, lazy boto3.
- [x] Encryption-at-rest: `EncryptingSerializer` (null default; Fernet optional).
- [x] Audit log: `JsonlAuditSink` + `AuditLogger` (never crashes request path).
- [x] Compliance export: zip bundle (manifest + traces + audit.jsonl).
- [x] HTTP RBAC enforcement: 401/403 correctly returned; audit every auth'd route.
- [x] Auth disabled = Phase 6 compatible (anonymous = ADMIN, full access).
- [x] ruff + mypy(strict) + full pytest (188) green.

## Phase 8 — Performance & Scale ✅
STOP — awaiting approval before Phase 9.

**Built:**
- Connection pooling: `SimpleConnectionPool` (queue.Queue, thread-safe);
  `_PooledConnection` proxy (close → return to pool); `pooled_sqlite_store()` /
  `pooled_postgres_store()` factories. `Config.pool_size` wires it.
- Async write path: `BufferedTraceStore` (ThreadPoolExecutor); `put()` returns
  immediately; reads always synchronous; `flush(timeout)` + `close()` lifecycle;
  context manager support. `Config.write_buffer_workers` wires it.
- W3C TraceContext: `TraceContext` frozen dataclass (trace_id/parent_id/flags,
  `sampled` property, `with_sampled()`); `W3cCodec` — `encode()`/`decode()`
  (`traceparent` header format); `inject(carrier, …)` / `extract(carrier)`
  propagation helpers. `adapters/propagation/w3c.py`.
- OTel bridge: `OtelExporter` (stdlib-only OTLP/HTTP JSON; no third-party deps);
  ULID → 128-bit/64-bit OTel IDs via SHA-256; SpanKind → CLIENT/SERVER/INTERNAL
  mapping; `_build_otlp_payload` helper; live HTTPServer round-trip tested.
  `Config.otel_endpoint` / `otel_service_name` + `"otlp-json"` in export list.
- ADR-0011 documents all four design decisions.
- Tests (57 new, 245 total green): 10 connection pool + 13 buffered store +
  24 trace context / W3C codec + 20 OTel exporter.
- ruff clean; mypy --strict clean (106 source files).

**Exit criteria — all met:**
- [x] Connection pooling for sqlite/postgres: `SimpleConnectionPool` + thread-safe.
- [x] Async write path: `BufferedTraceStore` (non-blocking put, flush, close).
- [x] W3C TraceContext: encode/decode/inject/extract; `TraceContext` domain type.
- [x] OTel bridge: `OtelExporter` (OTLP/JSON, stdlib only, live HTTP round-trip).
- [x] All wired into `Config` composition root (additive, no breaking changes).
- [x] ruff + mypy(strict) + full pytest (245) green.

## Phase 9 — Multi-Tenant SaaS ✅

**Built:**
- Tenant isolation: `TenantRoutingStore` (thread-local per-request activation);
  `make_local_json_routing_store()` / `make_default_activated_store()` factories;
  `X-Tenant-Id` header extraction in server; per-tenant stores at
  `{path}/tenants/{tenant_id}/`; `validate_tenant_id()` in domain.
- Rate limiting: `TokenBucketRateLimiter` (O(1), stdlib `time.monotonic()`);
  per-principal `_Bucket` (lazy, double-checked lock); HTTP 429 with `Retry-After`
  header; `Config.rate_limit_rps` wires it.
- Metrics endpoint: `MetricsRegistry` (thread-safe, Prometheus text format, stdlib
  only); `/metrics` public route; `agent_recorder_requests_total{method,status}`,
  `agent_recorder_rate_limited_total{principal_id}`; `Config.metrics_enabled`.
- Distributed tracing correlation: W3C `traceparent` extracted from every request
  (using Phase 8 `w3c.py`); forwarded into `AuditLogger.record()` `detail` kwarg;
  `X-Trace-Id` response header; no AuditEvent schema change.
- k8s manifests: `deploy/k8s/` — Deployment, Service, ConfigMap, PVC; non-root
  securityContext; liveness/readiness probes; Prometheus annotations.
- Helm chart: `deploy/helm/` — Chart.yaml, values.yaml, templates/deployment.yaml,
  templates/service.yaml, templates/configmap.yaml, templates/_helpers.tpl.
- ADR-0012 documents all four design decisions.
- Tests (48 new, 293 total green): 11 tenant store + 11 rate limiter + 15 metrics +
  11 multi-tenant integration.
- ruff clean; mypy --strict clean (115 source files).

**Exit criteria — all met:**
- [x] Tenant isolation: per-tenant TraceStore, directory-level separation, 400 on
      invalid tenant ID, X-Tenant-Id header routing.
- [x] Rate limiting: token bucket per principal, 429 + Retry-After on exceeded.
- [x] Metrics endpoint: /metrics (Prometheus text), request counters, rate-limit
      counters; no auth required; zero new deps.
- [x] k8s manifests: Deployment + Service + ConfigMap + PVC.
- [x] Helm chart: fully parameterized values.yaml + templates.
- [x] Distributed tracing correlation: W3C traceparent → audit detail + X-Trace-Id.
- [x] ruff + mypy(strict) + full pytest (293) green.

## Standing guardrails
Additive only · no breaking changes · never rebuild SCP · STOP after each phase
for approval · every feature tested · every significant decision an ADR.
See [[11-trust-boundaries]], [[04-roadmap]], [[15-testing-strategy]].
