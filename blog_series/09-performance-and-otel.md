---
title: "Performance as a Test, OpenTelemetry Without the SDK"
subtitle: "Buffered writes, connection pooling, and W3C/OTLP in ~100 lines of stdlib"
tags: [performance, opentelemetry, distributed-tracing, python, testing]
series: "Building Agent Recorder"
---

# Performance as a Test, OpenTelemetry Without the SDK

An observability tool has a credibility problem to solve before anyone will adopt
it: *"won't recording slow my agent down?"* And an interop problem right after:
*"can I get this into the tracing tools I already run?"*

This post is about how [Agent Recorder](01-flagship-you-cant-debug-what-you-cant-replay.md)
answers both — by treating **performance as a test you can't merge past**, and by
speaking **OpenTelemetry without importing the OpenTelemetry SDK**.

## Performance is a correctness property

Most projects measure performance occasionally, in a benchmark someone runs by hand
and forgets. That's how regressions sneak in: nobody notices the capture path got
3× slower until a user does.

I made performance a **gate** — ordinary tests, in CI, that fail the build if a
budget is blown (see `tests/benchmark/`). Three of them:

| Gate | Budget | What it protects |
|------|--------|------------------|
| Capture overhead | **< 50 µs/span** | the agent's hot path |
| Replay latency | **< 200 ms** (50 spans) | interactive debugging |
| Diff latency | **< 500 ms** (50 spans) | interactive comparison |

The capture budget is derived, not arbitrary:

```python
REFERENCE_STEP_SECONDS = 1e-3        # a deliberately tiny 1 ms agent step
OVERHEAD_BUDGET = 0.05               # 5%
PER_SPAN_BUDGET_SECONDS = REFERENCE_STEP_SECONDS * OVERHEAD_BUDGET   # 50 µs
assert per_span < PER_SPAN_BUDGET_SECONDS
```

The framing matters: even against a *deliberately conservative* 1 ms step, capture
must stay under 5%. Real agent steps — an LLM call, a tool round-trip — are
hundreds of milliseconds, so the real-world overhead is a fraction of a percent. The
fear ("recording will slow my agent") is answered not with a blog claim but with a
red build if it ever becomes true.

```mermaid
flowchart LR
    PR["Pull request"] --> CI["CI"]
    CI --> G1["capture < 50µs?"]
    CI --> G2["replay < 200ms?"]
    CI --> G3["diff < 500ms?"]
    G1 & G2 & G3 -->|any fail| RED["❌ build fails"]
    G1 & G2 & G3 -->|all pass| GREEN["✅ merge"]
```

## Keeping capture cheap under load

Two adapters keep the hot path fast when traffic climbs (ADR-0011), both behind the
existing `TraceStore` port so nothing upstream changes.

**Async writes.** `BufferedTraceStore` wraps any store and hands `put()` off to a
thread pool, so recording doesn't block the agent on disk or network I/O:

```python
class BufferedTraceStore:
    def put(self, trace: Trace) -> None:
        self._pool.submit(self._inner.put, trace)   # non-blocking
    def flush(self, timeout: float | None = None) -> None: ...
```

Reads stay synchronous (you want them consistent), and a `flush()` / context-manager
`close()` drains pending writes so nothing is lost on shutdown.

**Connection pooling.** `SimpleConnectionPool` fronts SQLite/Postgres with a
`queue.Queue` of reusable connections. A `_PooledConnection` proxy returns the
connection to the pool on `close()` instead of destroying it — so a busy threaded
server isn't paying connection-setup cost per request.

Both are decorators over the same port from
[post 2](02-recording-immutable-traces.md). The recording logic never learns that
writes became async or that connections are pooled. That's the dividend of pushing
storage behind a port early.

## OpenTelemetry without the OpenTelemetry SDK

Now interop. Teams already run Jaeger, Tempo, Datadog, Honeycomb. To be useful,
agent traces have to flow into those. The standard way is `opentelemetry-sdk` — a
large dependency tree that would blow the zero-dependency rule to pieces.

So I asked: *how much of OpenTelemetry do I actually need, and how big is it?* The
answer turned out to be "two small things, about a hundred lines."

**W3C TraceContext propagation.** The `traceparent` header is a simple, well-specced
format. Encoding and decoding it is a handful of string operations:

```python
# 00-<32 hex trace_id>-<16 hex parent_id>-<2 hex flags>
ctx = w3c.extract(request_headers)        # parse an inbound traceparent
w3c.inject(carrier, trace_id, parent_id)  # emit one downstream
```

That's enough to correlate an agent run with the distributed trace it lives inside.
The server even extracts the inbound `traceparent` and echoes the trace id back as an
`X-Trace-Id` response header, threading agent cognition into the broader request
trace.

**OTLP/JSON export.** The OpenTelemetry wire protocol has a JSON-over-HTTP form. An
exporter that POSTs it is just `urllib` plus a mapping from our domain to the OTLP
schema:

```python
class OtelExporter:
    def export(self, trace: Trace) -> None:
        payload = self._build_otlp_payload(trace)    # domain -> OTLP JSON
        # POST via urllib to the OTLP/HTTP endpoint — no otel-sdk
```

```mermaid
flowchart LR
    TR["Agent Recorder Trace"] --> MAP["map → OTLP JSON"]
    MAP --> POST["urllib POST /v1/traces"]
    POST --> COL["OTel Collector"]
    COL --> JAEGER["Jaeger / Tempo / Datadog"]
```

The mapping has real engineering in it — ULIDs are hashed (SHA-256) into OTel's
16-byte trace / 8-byte span ids, and span kinds map to OTel `SpanKind`s
(LLM/TOOL/RETRIEVAL → CLIENT, AGENT → SERVER, others → INTERNAL). But it's all
stdlib, it's tested against a live HTTP round-trip, and it adds **zero** dependencies.

Enable it with config:

```python
ar.configure(export=["json", "otlp-json"],
             otel_endpoint="http://localhost:4318/v1/traces")
```

## The trade-off, stated honestly

Owning ~100 lines of W3C/OTLP code instead of importing the SDK is a real
maintenance choice. If the spec evolves, that's my code to update. I took the trade
deliberately: for this product, the value of "installing it never touches your
dependency tree" exceeds the cost of maintaining a small, well-tested codec. The
official SDK is the right call for a service that's already heavy; it's the wrong
call for a library whose entire value proposition is being weightless.

That's the meta-lesson of the whole performance-and-interop phase: **measure the
thing you're afraid of, and own the small pieces that protect a big principle.** A
50 µs gate beats a paragraph of reassurance, and 100 lines of OTLP beats a 40-package
dependency you can't afford.

## Try it

```bash
uv run pytest tests/benchmark/      # watch the gates pass
uv run pytest tests/property/       # determinism guarantees
```

---

*Part 9 of **Building Agent Recorder**. ⭐ the repo if performance-as-a-test is your
discipline too. Finale: [multi-tenant isolation without touching a single
handler](10-multi-tenant-saas.md).*
