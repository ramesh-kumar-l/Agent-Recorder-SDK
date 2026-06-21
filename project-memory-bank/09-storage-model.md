# 09 — Storage Model

## Principle
Storage is a **driven port**; the domain never knows the backend. See [[02-system-architecture]].

## Ports
- `TraceStore` — `put(trace)`, `get(trace_id)`, `query(filter)`, `list()`.
- `SnapshotStore` — Phase 4.
- `BlobStore` — content-addressed storage for large payloads (`*_ref`). Key = `sha256(content)`.
- `Exporter` — JSON / OTel egress (not a store). See [[12-observability-model]].

## Adapters (by maturity)
| Adapter | Phase | Use |
|---|---|---|
| `LocalJSONStore` | 1 | Default. One file per trace under `.agent-recorder/traces/`. Zero-config. |
| `SQLiteStore` | 1–2 | Indexed local queries, single-file DB. |
| `S3/GCSBlobStore` | 7 | Durable blob backend for refs. |
| `PostgresStore` | 7 | Multi-user, RBAC, retention at scale. |

## Layout (local default)
```
.agent-recorder/
  traces/<trace_id>.json
  blobs/<sha256>            # referenced large payloads
  index.sqlite             # optional fast query index
```

## Data model rules
- Traces are **append-only**; sealing is final. Updates = new linked trace.
- Large payloads (messages, completions, tool I/O) stored once in `BlobStore`, referenced by hash → natural dedup.
- Every record carries `schema_version`; readers migrate forward only.

## Retention (Phase 7 hooks designed now)
- Retention policy is a port (`RetentionPolicy`) applied by a sweeper; default = keep forever locally.
- PII redaction happens **before** persistence, not after. See [[10-security-model]].

## Encryption
- At rest: pluggable `Encryptor` port; default off locally, required for remote stores. See [[10-security-model]].

## Performance
- Write path must stay within the <5% capture overhead budget — persistence is async/batched off the hot path. See [[16-performance-targets]].

See also: [[06-trace-model]], [[13-api-contracts]].
