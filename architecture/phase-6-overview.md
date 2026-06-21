# Phase 6 — Visualization Platform Overview

Read-only HTTP API (pure stdlib) + dark-first TS/React UI over the existing
Phase 1–5 use cases. The web tier adds **no business logic**: routes call
engines and serialize with existing codecs. See ADR-0008.

## Flow

```
Browser (React SPA, :5173 dev)
   │  fetch /api/*            (vite proxy → :8787 in dev; same-origin in prod)
   ▼
agent_recorder.server (stdlib http.server, :8787)
   app.py     ── regex route table, CORS, error→status mapping, never crashes
   handlers.py ── ApiContext{recorder, replay, diff, snapshot, rca engines}
   │                each handler = engine call + existing codec → dict
   ▼
Existing engines (Recorder / ReplayEngine / DiffEngine / SnapshotEngine / RcaEngine)
   ▼
LocalJSONStore (read-only)
```

## API surface (all GET, JSON)

| Route | Handler | Engine → codec |
| --- | --- | --- |
| `/api/health` | `health` | — |
| `/api/traces` | `list_traces` | `recorder.list_ids/get` → summaries |
| `/api/traces/{id}` | `get_trace` | `recorder.get` → `trace_to_dict` |
| `/api/traces/{id}/replay` | `get_replay` | `replay_engine.replay` → `replay_to_dict` |
| `/api/traces/{id}/rca` | `get_rca` | `rca_engine.analyze` → `rca_to_dict` |
| `/api/diff?left=&right=` | `get_diff` | `diff_engine.diff` → `diff_to_dict` |
| `/api/snapshots` | `list_snapshots` | `snapshot_engine.list_ids/get` → summaries |
| `/api/snapshots/{id}` | `get_snapshot` | `snapshot_engine.get` → `snapshot_to_dict` |

Error mapping: `ReplayError`/`DiffError`/`RcaError` → 404, `ValueError` → 400,
anything else → 500 (logged). Missing trace/snapshot → 404 with `{error}`.

## Eight screens (`frontend/src/screens/`)

Trace Explorer · Timeline (span waterfall) · Replay (step-through) · Context
Inspector · Decision Graph (span tree, RCA root cause flagged) · Diff · Root
Cause · Settings. Shared `useApi` hook owns request lifecycle/abort; shared
components: `Layout`, `StatusBadge`, `States` (Async/Spinner/Error/Empty),
`JsonView`, `TracePicker`.

## Invariants
- Read-only: no mutation endpoints, no new persistence, no new ports.
- Zero new SDK runtime deps (server is stdlib; frontend deps live in `frontend/`).
- Strict modularity: every server and UI file < 300 lines.
- Trust boundary unchanged: the API only reads already-redacted artifacts; it
  never reaches SCP internals.
- Localhost/dev posture: CORS `*`, no auth — Phase 7 owns RBAC/retention.

## Tests
- Python: `tests/integration/test_server_api.py` — handler-level contract for
  every use case + a live-server socket round trip (routing, CORS, 404/400).
- Frontend: vitest (`src/test/`) for the API client (unwrap/error/network) and
  components (StatusBadge, TraceExplorer rows + empty state); Playwright
  (`e2e/app.spec.ts`) for the 8-screen shell, explorer→timeline nav, and the
  settings health probe against a seeded store.
