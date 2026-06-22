---
title: "A Zero-Dependency HTTP API (and a React UI on Top)"
subtitle: "Holding the no-dependencies line all the way to the transport layer"
tags: [python, http, api-design, react, software-architecture]
series: "Building Agent Recorder"
---

# A Zero-Dependency HTTP API

By this point in [the series](01-flagship-you-cant-debug-what-you-cant-replay.md) we
can record, replay, diff, and explain agent runs from Python and the CLI. Now we
need a way to *look* at all of it — a web API and a UI. The obvious move is
`pip install fastapi uvicorn` and go.

I didn't. And this post is about why holding the **zero-dependency** line — even at
the HTTP layer — was worth the extra effort, and how `http.server` from the standard
library turned out to be entirely enough.

## The constraint, restated

From day one (ADR-0001), the rule was: **the SDK has zero runtime dependencies.**
Pure standard library. The reasoning is adoption — an observability tool gets
evaluated in five minutes, and "it pulls in 40 transitive packages and pins an old
`pydantic`" is how it gets closed in four.

It would have been easy to make an exception for the API. "The server is optional,
surely it can have deps." But exceptions metastasize. If the server needs FastAPI,
and FastAPI needs Starlette and pydantic and uvicorn, then the moment a user runs
the server they're back in dependency hell — and the clean core stops mattering. So
the line held all the way out to the transport layer (ADR-0008).

## `http.server` is more than you think

Python's standard library ships a perfectly serviceable threaded HTTP server. You
subclass a handler, implement `do_GET` / `do_POST` / `do_DELETE`, and you're off:

```python
class _RequestHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self._handle("GET")

class _ApiServer(ThreadingHTTPServer):
    daemon_threads = True
```

`ThreadingHTTPServer` gives you a thread per request — which, for a read-mostly
observability API, is exactly right. No async framework required.

The one thing the stdlib doesn't give you is routing. So I wrote a ~10-line router:
compile each route pattern (`/api/traces/{id}`) into a regex once at startup, then
match per request.

```python
def _compile(pattern: str) -> re.Pattern[str]:
    regex = re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", pattern)
    return re.compile("^" + regex + "$")

# method -> [(compiled_pattern, route)]
_BY_METHOD: dict[str, list[tuple[re.Pattern[str], Route]]] = {}
```

```mermaid
flowchart LR
    REQ["GET /api/traces/01H8.../rca"] --> M["Match by method"]
    M --> R["Regex table"]
    R --> H["Handler(ctx, params, query)"]
    H --> J["JSON response"]
```

That's the whole framework. A dict of compiled patterns and a loop. No magic, no
decorators-as-DSL, nothing to learn. And because it's so small, the request
lifecycle is completely legible — which matters a lot when you add auth.

## The routes

The read API is intentionally small and uniform — every analysis verb from the SDK,
exposed as a GET:

| Route | Returns |
|-------|---------|
| `GET /api/health` | liveness (public) |
| `GET /api/traces` | list of traces |
| `GET /api/traces/{id}` | one trace |
| `GET /api/traces/{id}/replay` | a replay session |
| `GET /api/traces/{id}/rca` | an RCA report |
| `GET /api/diff?left=..&right=..` | a structural diff |
| `GET /api/snapshots`, `/api/snapshots/{id}` | snapshots |

Each handler is a thin function that calls the same application engines the CLI uses
and returns a dict. The serialization codecs from the rest of the project do the
rest. One core, three front doors (Python, CLI, HTTP).

## Errors that never crash the server

A handler can hit a missing trace, bad input, or an unexpected bug. The dispatcher
maps each cleanly to a status code and — critically — **never lets one bad request
take down the server**:

```python
try:
    status, body = route.handler(ctx, params, query)
except _NOT_FOUND_ERRORS as exc:
    status, body = 404, {"error": str(exc)}
except ValueError as exc:
    status, body = 400, {"error": str(exc)}
except Exception:                      # last-resort guard
    _log.exception("unhandled error in handler")
    status, body = 500, {"error": "internal server error"}
```

Domain "not found" errors become 404, bad input becomes 400, and anything
unexpected is logged and returns a 500 — but the server keeps serving. The same
fail-safe philosophy as the recorder, applied to the edge.

## The UI: a separate tree, by design

The React UI lives in its own `frontend/` directory with its own build (Vite +
TypeScript strict). It is *not* part of the Python package, and that's deliberate:
the SDK's zero-dependency promise is about *Python* dependencies. Bundling a node
build into the wheel would violate the spirit of it and couple two very different
release cadences.

```mermaid
flowchart LR
    subgraph py["Python package (zero deps)"]
        API["http.server API"]
    end
    subgraph fe["frontend/ (separate)"]
        UI["React + TS, 8 screens"]
    end
    UI -->|"fetch JSON"| API
```

The UI talks to the API over plain `fetch` — no data-fetching framework, CORS
opened by the server for local dev. Eight dark-first screens cover the traces list,
a trace detail with the replay scrubber, the diff view, RCA, and snapshots. Start it
with two commands:

```bash
agent-recorder-server --path .agent-recorder --port 8787
cd frontend && npm install && npm run dev
```

## What the constraint bought me

Maintaining a hand-rolled router and request loop is real work. Was it worth it?

For *this* product, unambiguously yes. The payoff shows up the instant someone runs
`pip install agent-recorder` and nothing else moves in their environment. No version
conflicts, no "why is my FastAPI suddenly a different major version," no supply-chain
surface beyond the standard library. For a tool whose entire pitch is "adopt me
without fear," the dependency count *is* the product.

There's also a quieter benefit: the API is small enough that I understand every line
of it, which made adding RBAC, rate limiting, and Prometheus metrics later
(posts [8](08-enterprise-rbac-encryption.md)–[10](10-multi-tenant-saas.md)) a matter
of editing one clear request lifecycle, not fighting a framework's middleware
abstractions.

The lesson generalizes: **default to a dependency, but know what the standard
library can already do.** For a read-mostly JSON API, the answer is "basically all
of it." Reaching for a framework is a choice, not a requirement — and sometimes the
constraint of not reaching for one produces a simpler system.

## Try it

```bash
python scripts/seed_golden.py
agent-recorder-server --path .agent-recorder --port 8787
curl -s http://127.0.0.1:8787/api/traces
```

---

*Part 7 of **Building Agent Recorder**. ⭐ the repo if zero-dependency maximalism
speaks to you. Next: [adding enterprise features — RBAC, encryption, retention —
without bloating the core](08-enterprise-rbac-encryption.md).*
