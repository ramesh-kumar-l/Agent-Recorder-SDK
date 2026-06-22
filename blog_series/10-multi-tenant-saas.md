---
title: "Multi-Tenant Isolation Without Touching a Single Handler"
subtitle: "Thread-local routing, token-bucket rate limiting, Prometheus, and Helm/k8s"
tags: [multi-tenancy, saas, kubernetes, observability, python]
series: "Building Agent Recorder"
---

# Multi-Tenant Isolation Without Touching a Single Handler

This is the finale of [the series](01-flagship-you-cant-debug-what-you-cant-replay.md).
We've gone from "record an agent run" all the way to an enterprise-ready system. The
last phase turns it into something you could run as a **multi-tenant SaaS** — tenant
isolation, per-customer rate limiting, Prometheus metrics, and a Helm/k8s deploy.

The constraint that made it interesting: do all of this **additively**, without
rewriting the handlers, and without adding a dependency. Here's how each piece fell
out of a single good abstraction.

## Tenant isolation: the thread-local routing store

The naive way to add multi-tenancy is to thread a `tenant_id` through every query in
every handler. That's invasive, error-prone (forget one and you leak data across
tenants), and it touches dozens of files.

I did the opposite. The server runs a thread per request
([post 7](07-zero-dependency-http-api.md)), so I made the *active tenant* a
thread-local fact, and slid a routing store in front of the real store:

```python
class TenantRoutingStore:
    def __init__(self, factory: Callable[[str], Any]) -> None:
        self._local = threading.local()
        self._stores: dict[str, Any] = {}
        self._lock = threading.Lock()

    def activate(self, tenant_id: str) -> None:
        validate_tenant_id(tenant_id)        # reject junk early
        self._local.tenant = tenant_id

    def _active_store(self):
        tid = self._local.tenant
        store = self._stores.get(tid)
        if store is None:                    # lazy, double-checked
            with self._lock:
                store = self._stores.setdefault(tid, self._factory(tid))
        return store

    # put / get / list_ids / delete all delegate to _active_store()
```

Each tenant gets its own store under `{base}/tenants/{tenant_id}/` — **filesystem-
level isolation**, not a shared table with a `WHERE tenant_id = ?` you can forget.

The server activates the tenant once, per request, before dispatch:

```python
tenant_id = self.headers.get("X-Tenant-Id", DEFAULT_TENANT)
ctx.tenant_routing_store.activate(tenant_id)   # 400 if invalid
```

```mermaid
flowchart TD
    REQ["Request<br/>X-Tenant-Id: acme"] --> ACT["routing.activate('acme')<br/>(thread-local)"]
    ACT --> DISP["dispatch → existing handler"]
    DISP --> AS["_active_store()"]
    AS --> S1["tenants/acme/"]
    REQ2["Request<br/>X-Tenant-Id: globex"] --> S2["tenants/globex/"]
```

And here's the payoff: **every existing handler works unchanged.** They call
`store.put()` / `store.get()` exactly as before. The routing store transparently
sends each call to the right tenant's store based on the thread-local set at the
edge. Isolation without invasion (ADR-0012).

## Rate limiting: a token bucket per principal

A SaaS needs to stop one customer from starving the rest. Classic answer, classic
algorithm — a **token bucket** per principal, O(1), pure stdlib:

```python
class _Bucket:
    def consume(self) -> bool:
        now = time.monotonic()
        self._tokens = min(self._capacity,
                           self._tokens + (now - self._last) * self._rate)
        self._last = now
        if self._tokens >= 1.0:
            self._tokens -= 1.0
            return True
        return False
```

Buckets are created lazily per principal (double-checked locking), refilled from
`time.monotonic()` so they're immune to wall-clock jumps. When a bucket is empty, the
server returns the correct HTTP citizen's response — `429 Too Many Requests` with a
`Retry-After` header:

```python
if not ctx.rate_limiter.is_allowed(principal.id):
    self.send_response(429)
    self.send_header("Retry-After", str(int(retry) + 1))
```

It's enabled by config (`rate_limit_rps`), and like everything else, it's off by
default — the single-user local experience is untouched.

## Metrics: Prometheus text, no client library

Operations means metrics, and the default reflex is `pip install prometheus_client`.
But the Prometheus exposition format is just text:

```
# HELP agent_recorder_requests_total Total HTTP requests by method and status
# TYPE agent_recorder_requests_total counter
agent_recorder_requests_total{method="GET",status="200"} 2
```

A thread-safe registry of counters and gauges that renders that format is a small
class — so the `/metrics` endpoint is zero-dependency too:

```python
class MetricsRegistry:
    def increment(self, name, labels=None, *, description="", amount=1.0): ...
    def render(self) -> str: ...     # Prometheus text exposition format
```

The server increments `agent_recorder_requests_total{method,status}` and
`agent_recorder_rate_limited_total{principal_id}` per request. There's a small
trick to make `/metrics` return text instead of JSON without a second response path:
the handler returns a sentinel dict `{"_prometheus_text": text}`, and the writer
notices the key and switches the content type. One response path, format chosen by
data.

```bash
curl -s http://127.0.0.1:8787/metrics
```

## Correlation: threading agent traces into distributed traces

Reusing the W3C codec from [post 9](09-performance-and-otel.md), the server extracts
the inbound `traceparent`, attaches its trace id to the audit record's `detail`
dict, and returns it as an `X-Trace-Id` response header. So an agent run recorded
here is correlated with the broader distributed trace it participated in — no
schema change required, just the existing audit `detail` field carrying the id.

## Shipping it: Helm + k8s

Finally, the bits that make it deployable: `deploy/k8s/` and `deploy/helm/`.

- **Deployment** with a non-root `securityContext` (`runAsNonRoot`, `runAsUser`),
  liveness/readiness probes on `/api/health`, and Prometheus scrape annotations.
- **Service**, **ConfigMap** (all the config env vars), and a **PVC** for the store.
- A parameterized **Helm chart** (`values.yaml`, `_helpers.tpl`, templates) so the
  whole thing is one `helm install` away.

```mermaid
flowchart TB
    H["helm install"] --> DEP["Deployment<br/>(non-root, probes)"]
    DEP --> POD["Pod: agent-recorder-server"]
    POD --> PVC["PersistentVolume (tenants/)"]
    POD --> MET["/metrics → Prometheus"]
    SVC["Service"] --> POD
```

## The thread that ran through all nine phases

Look back at how each feature in *this* phase landed:

- Tenant isolation → a routing store behind the existing `TraceStore` port.
- Rate limiting, metrics, correlation → middleware at the one request lifecycle.
- Deployment → config the system already exposed, wrapped in manifests.

Nothing required rewriting what came before. That's not luck — it's the compounding
return on decisions made in phase 1: **push every side effect behind a port, keep
one clear seam at the edge, and make new behavior additive.** Multi-tenancy, the
kind of feature that wrecks codebases, slotted in because the seams were already in
the right places.

That's the real moral of the whole series. The flashy parts — deterministic replay,
structural diff, conservative RCA — get the attention. But what made them *and*
everything after them tractable was boring discipline: immutable domain, ports for
non-determinism and I/O, fail-safe edges, performance as a test, and additive
change. Get the boring parts right and the impressive parts become possible.

## Try the whole thing

```bash
git clone <repo> && cd Agent-Recorder-SDK
uv venv && uv pip install -e ".[dev]"
python scripts/seed_golden.py
agent-recorder rca <failing_tool_id>
agent-recorder-server --path .agent-recorder --port 8787   # then open the UI
```

Nine phases, 293 tests, `mypy --strict`, zero runtime dependencies. Record → replay
→ diff → explain.

---

*The finale of **Building Agent Recorder**. If this series was useful, ⭐ the repo,
run `scripts/seed_golden.py`, and tell me what you'd build next. Thanks for reading
all ten.* 🎥

**The series:** [1. Intro](01-flagship-you-cant-debug-what-you-cant-replay.md) ·
[2. Recording](02-recording-immutable-traces.md) ·
[3. Replay](03-deterministic-replay.md) · [4. Diff](04-structural-diff.md) ·
[5. Snapshots](05-context-snapshots-trust-boundaries.md) ·
[6. RCA](06-root-cause-analysis.md) · [7. API](07-zero-dependency-http-api.md) ·
[8. Enterprise](08-enterprise-rbac-encryption.md) ·
[9. Performance](09-performance-and-otel.md) · 10. Multi-tenant.
