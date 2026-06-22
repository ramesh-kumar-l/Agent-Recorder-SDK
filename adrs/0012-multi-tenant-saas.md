# ADR-0012 — Multi-Tenant SaaS / Production Ops

**Status:** Accepted
**Phase:** 9
**Date:** 2026-06-22

## Context

Phase 9 adds four production-readiness capabilities to the HTTP server:
tenant isolation, per-principal rate limiting, a Prometheus-compatible `/metrics`
endpoint, and distributed trace correlation via W3C TraceContext headers.
All are additive; existing single-tenant behaviour is unchanged when new config
fields are left at their defaults.

## Decisions

### 1. Tenant isolation via thread-local routing store

**Decision:** `TenantRoutingStore` wraps a factory `Callable[[tenant_id], TraceStore]`
and routes each thread's TraceStore operations to an isolated per-tenant instance.
The server calls `routing_store.activate(tenant_id)` at the start of each request
(extracted from `X-Tenant-Id` header). Per-tenant `LocalJSONStore` instances are
rooted at `{base_path}/tenants/{tenant_id}/`. Tenant IDs are validated as
alphanumeric-plus-hyphen-underscore strings (safe as directory components and header
values). All existing handlers remain unchanged — they call `ctx.recorder.get(...)` as
before; the underlying store has already been switched on their thread.

**Alternatives considered:**
- Separate DB schema per tenant: complex schema migrations per tenant.
- Column-based SQL namespace: requires query scoping in every SQL statement.

**Rationale:** Thread-local activation is transparent to existing handlers. Per-directory
isolation gives filesystem-level separation and simplifies per-tenant backup/restore.

### 2. Token bucket rate limiting per principal

**Decision:** `TokenBucketRateLimiter` implements the classic token bucket algorithm using
`time.monotonic()`. Each principal gets a `_Bucket` lazily via `RateLimiterRegistry`
(double-checked locking under `threading.Lock`). Burst capacity equals one second of
tokens. Rate-limited requests receive HTTP 429 with a `Retry-After` header. Rate
limiting is disabled when `Config.rate_limit_rps == 0.0` (the default).

**Alternatives considered:**
- Sliding window counter: more accurate burst detection, but requires per-request
  timestamp storage and more complexity.
- Redis-backed: enables distributed rate limiting across nodes, but adds a runtime
  dependency; in-process is sufficient for single-node deployments.

**Rationale:** Token bucket is O(1) per check, stdlib-only, and battle-proven.
Per-principal (not per-IP) aligns with the existing RBAC model.

### 3. Prometheus text format (stdlib, zero dep)

**Decision:** `MetricsRegistry` stores counters and gauges in thread-safe `dict`s and
serializes to the Prometheus text exposition format using `str.format()`. No
`prometheus_client` library dependency. The `/metrics` endpoint is public (no
permission required), consistent with Prometheus scraping convention (typically
protected at the network layer, not the application layer).

**Metrics exposed:** `agent_recorder_requests_total{method,status}`,
`agent_recorder_rate_limited_total{principal_id}`, `agent_recorder_traces_total`,
`agent_recorder_tenant_requests_total{tenant_id}` (only when multi-tenancy enabled).

**Alternatives considered:**
- `prometheus_client` library: well-maintained but adds ~2MB of deps and a background
  thread for the default registry.

**Rationale:** The text format is a stable, well-documented standard. Users who need
push-gateway or histogram buckets can replace `MetricsRegistry` with a thin wrapper
around `prometheus_client` — the interface is compatible.

### 4. W3C TraceContext correlation in audit events

**Decision:** The request handler extracts the `traceparent` header from every inbound
request using the existing `adapters/propagation/w3c.py` codec (Phase 8). The extracted
value is passed as `traceparent=...` in `AuditLogger.record()` `detail` kwargs.
No new field on `AuditEvent`; the `detail` dict carries it. Responses include an
`X-Trace-Id` header (the 32-hex trace_id component) for client-side correlation.

**Rationale:** Fully additive — no AuditEvent schema change, no migration required.
Clients can correlate SDK audit entries with upstream distributed traces by matching
`traceparent` values.
