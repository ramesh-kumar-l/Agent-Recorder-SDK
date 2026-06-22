# Architecture Document — Agent Recorder SDK

## System overview

Agent Recorder is a **hexagonal (ports & adapters)** system with a pure,
immutable domain at the center and every side effect — storage, serialization,
clocks, IDs, transport, crypto, auth — pushed to the edges behind interfaces.
Capture is fail-safe (it never crashes the host agent) and determinism is a
first-class property: all non-determinism lives behind `Clock` and `IdGen` ports,
so a recorded trace replays identically.

The public surface is tiny — `import agent_recorder as ar` exposes `record`,
`replay`, `diff`, `rca`, `snapshot`, and a handful of getters — backed by a
layered core of ~115 files, none over 300 lines.

## Architecture diagram

```mermaid
flowchart TB
    subgraph Driving["Driving adapters (inbound)"]
        API["ar.record / replay / diff / rca / snapshot"]
        CLI["agent-recorder CLI"]
        HTTP["stdlib HTTP API + React UI"]
    end

    subgraph App["Application (use cases)"]
        REC["Recorder"]
        RE["ReplayEngine"]
        DE["DiffEngine"]
        SE["SnapshotEngine"]
        RCA["RcaEngine"]
    end

    subgraph Domain["Domain (pure, immutable)"]
        T["Trace / Span / Event"]
        VO["Value objects: Status, TokenUsage, Cost, Redaction"]
        ART["ReplaySession / TraceDiff / RcaReport / Snapshot"]
    end

    subgraph Ports["Ports (interfaces)"]
        CK["Clock"]
        IG["IdGen"]
        TS["TraceStore"]
        SER["Serializer"]
        EXP["Exporter"]
        RED["Redactor"]
        SCP["SCP read-only ports"]
    end

    subgraph Driven["Driven adapters (outbound)"]
        LJS["LocalJSONStore"]
        SQL["SqlTraceStore (SQLite/PG)"]
        S3["S3BlobStore"]
        OTEL["OtelExporter (OTLP/JSON)"]
        FERN["FernetEncryptor"]
        STUB["SCP stubs"]
    end

    Driving --> App --> Domain
    App --> Ports
    Ports --> Driven
```

## Core components

| Layer | Responsibility | Representative files |
|-------|----------------|----------------------|
| **Domain** | Immutable `Trace`/`Span`, analysis artifacts, ULID, value objects. Zero I/O. | `domain/trace.py`, `domain/span.py`, `domain/diff.py`, `domain/rca.py` |
| **Application** | Use-case engines that orchestrate ports. One composition root per engine. | `application/recorder.py`, `application/replay/engine.py`, `application/diff/engine.py`, `application/rca/engine.py` |
| **Ports** | Abstract `Protocol`s for every side effect. | `ports/clock.py`, `ports/id_gen.py`, `ports/store.py`, `ports/serializer.py`, `ports/exporter.py` |
| **Adapters** | Swappable implementations; optional ones lazy-import heavy deps. | `adapters/storage/*`, `adapters/export/*`, `adapters/crypto/*` |
| **Edges** | CLI, stdlib HTTP server + RBAC, React UI, codecs, redaction. | `cli/main.py`, `server/app.py`, `serialization/*`, `redaction/*` |

**Key patterns:** composition root (wire dependencies once), ports-for-
nondeterminism (inject `Clock`/`IdGen`), codec-per-artifact (round-trip
serialization), decorator adapters (`EncryptingSerializer`, `BufferedTraceStore`),
and frozen-dataclass domain objects with `__post_init__` validation.

## Trade-offs (and why)

| Decision | Chosen | Rejected | Why |
|----------|--------|----------|-----|
| Dependencies | Zero runtime deps (stdlib) | pydantic / FastAPI / SQLAlchemy | Adoption-first; never break a host's deps. ADR-0001. |
| Default store | `LocalJSONStore`, one file per trace | SQLite-first / async-first | Zero-config, human-readable, crash-safe via atomic write. ADR-0003. |
| Replay | Reconstructive only (Phase 2) | Live re-execution | Determinism is provable; live replay risks side effects. ADR-0004. |
| Diff | Structural key alignment | Semantic/LLM diff | Semantic judgment is SCP's domain; structural diff is deterministic and cheap. ADR-0005. |
| IDs | ULID | UUIDv4 / auto-increment | Time-sortable, collision-resistant, deterministic under a seeded generator. ADR-0002. |
| Memory/policy | Store references only | Copy SCP content | Trust boundary; avoids duplication and data sprawl. ADR-0006. |

## Scaling strategy

- **Capture stays off the hot path.** Span construction is cheap immutable writes;
  large payloads are referenced by hash, not copied. Benchmark gate: capture
  overhead well under the 5% budget.
- **Async write path.** `BufferedTraceStore` (ThreadPoolExecutor) makes `put`
  non-blocking under load; reads stay synchronous. ADR-0011.
- **Connection pooling.** `SimpleConnectionPool` fronts SQLite/Postgres for
  concurrent server traffic.
- **Sampling.** Configurable sampling controls volume at 1M+ traces/day.
- **Multi-tenant isolation.** `TenantRoutingStore` routes per-thread to isolated
  per-tenant stores; token-bucket rate limiting per principal. ADR-0012.

## Reliability strategy

- **Fail-safe capture.** Recording failures degrade to warnings; the host agent's
  control flow and exceptions are never altered (`__exit__` returns `False`).
- **Atomic persistence.** Temp file + `os.replace()` — no half-written traces.
- **Immutability.** Domain objects are frozen; no shared mutable state across
  threads in the analysis path.
- **Determinism harness.** `FrozenClock` + `SequenceIdGen` give byte-stable
  golden artifacts; property tests assert replay/diff/RCA determinism.
- **Operability.** `/metrics` (Prometheus), `/api/health`, liveness/readiness
  probes, k8s manifests, and a Helm chart ship in Phase 9.

See: [`03-adr-collection`](03-adr-collection.md),
[`05-benchmark-report`](05-benchmark-report.md).
