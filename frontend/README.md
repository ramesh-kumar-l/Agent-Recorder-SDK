# Agent Recorder UI

Dark-first TypeScript/React console for the agent-recorder use cases. It is a
**read-only** client over the stdlib HTTP API (`agent_recorder.server`); it holds
no business logic of its own.

## Eight screens
| Route | Screen | Backing endpoint |
| --- | --- | --- |
| `/` | Trace Explorer | `GET /api/traces` |
| `/timeline` | Timeline (span waterfall) | `GET /api/traces/{id}` |
| `/replay` | Replay (step-through) | `GET /api/traces/{id}/replay` |
| `/context` | Context Inspector | `GET /api/snapshots`, `/snapshots/{id}` |
| `/graph` | Decision Graph | `GET /api/traces/{id}` + `/rca` |
| `/diff` | Diff | `GET /api/diff?left=&right=` |
| `/rca` | Root Cause | `GET /api/traces/{id}/rca` |
| `/settings` | Settings | `GET /api/health` |

## Develop
```bash
# 1. start the API (from the repo root) over a seeded store
python scripts/seed_store.py .agent-recorder
agent-recorder-server --path .agent-recorder      # serves :8787

# 2. start the UI (proxies /api -> :8787)
cd frontend
npm install
npm run dev                                        # serves :5173
```

## Test
```bash
npm run typecheck   # tsc --noEmit (strict)
npm run test        # vitest (components + api client)
npm run e2e         # Playwright (needs the API on :8787 + seeded store)
```

## Architecture notes
- No data-fetching framework: a tiny `useApi` hook (`src/api/useApi.ts`) owns
  request lifecycle and abort. The API is read-only and screens are independent,
  so a global cache would be over-engineering (see ADR-0008).
- Every file is < 300 lines; screens live one-per-file under `src/screens/`.
- Design tokens in `src/theme/tokens.css`; the app ships dark, light is a future
  `[data-theme="light"]` layer.
