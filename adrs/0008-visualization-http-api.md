# ADR-0008 — Visualization Platform: HTTP API + React UI

- Status: Accepted
- Date: 2026-06-22
- Phase: 6

## Context
Phase 6 adds a visualization platform: a premium dark-first TS/React UI with
eight screens (Trace Explorer, Timeline, Replay, Context Inspector, Decision
Graph, Diff, RCA, Settings) over an HTTP API that exposes the existing Python
use cases (record/replay/diff/snapshot/rca). The SDK is otherwise a zero-runtime
dependency library (ADR-0001), and the trust boundary forbids reimplementing SCP
reasoning (project-memory-bank/11-trust-boundaries.md).

## Decision
1. **The web layer holds no business logic.** Every route calls an existing
   engine and serializes with an existing codec (`trace_to_dict`,
   `replay_to_dict`, `diff_to_dict`, `rca_to_dict`, `snapshot_to_dict`). The API
   is a thin transport, not a new analysis surface.
2. **The HTTP server is pure stdlib `http.server`.** This preserves the SDK's
   zero-dependency identity (ADR-0001): the `agent_recorder.server` package adds
   no runtime dependency. A regex route table dispatches GET; the analysis
   errors (`ReplayError`/`DiffError`/`RcaError`) map to 404, `ValueError` to 400,
   and any other exception to 500 — the server never crashes on a bad request.
3. **Read-only.** No new persistence, no mutation endpoints, no new ports. The
   API only reads artifacts the SDK already owns, so the trust boundary and the
   redaction-before-persistence guarantees are unchanged.
4. **Engines are composed once per server** (`build_context`) and shared across
   threaded requests; they are stateless reads over the store.
5. **The frontend is a separate `frontend/` subtree** owning its own npm
   dependencies (React, Vite, vitest, Playwright). These never touch the SDK
   runtime. Data fetching is a tiny `useApi` hook rather than a framework: the
   API is read-only and screens are independent, so a global cache/query library
   would be unjustified complexity.
6. **CORS is permissive (`*`) and there is no auth.** The server is a local,
   developer-facing tool. Authentication, RBAC, retention and multi-user controls
   are explicitly Phase 7 (Enterprise).

## Consequences
- The UI degrades gracefully when the API is down (network errors surface as an
  actionable "is the API running?" state), and never depends on SCP internals.
- New use cases automatically need only a one-line route + existing codec to
  appear over HTTP; the contract stays in lock-step with the SDK.
- Binding to `0.0.0.0` or exposing the port beyond localhost is out of scope
  until Phase 7 adds authentication — documented as a deployment caveat.

## Alternatives rejected
- **FastAPI/uvicorn**: nicer DX and OpenAPI, but adds runtime dependencies; would
  require an optional extra to keep the SDK zero-dep. Deferred — stdlib is
  sufficient for a read-only local API.
- **Business logic in the API layer** (e.g. computing diffs in the handler):
  rejected; it would fork analysis behavior away from the tested engines.
- **A data-fetching framework (React Query/SWR)**: rejected for a read-only,
  screen-independent UI as premature complexity (CLAUDE.md: Simplicity First).
- **Server-side rendering / Next.js**: rejected; a static SPA over a localhost
  API is simpler to build, test and ship for a developer tool.
