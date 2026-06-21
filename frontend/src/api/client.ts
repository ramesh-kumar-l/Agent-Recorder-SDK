// Thin typed fetch wrapper over the read-only HTTP API. No state, no caching —
// the useApi hook owns request lifecycle. Base URL is same-origin (/api),
// proxied to the Python server in dev (see vite.config.ts).
import type {
  ReplaySession,
  RcaReport,
  SnapshotSummary,
  Trace,
  TraceDiff,
  TraceSummary,
} from "./types";

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

const BASE = "/api";

async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  let resp: Response;
  try {
    resp = await fetch(`${BASE}${path}`, { signal });
  } catch (cause) {
    throw new ApiError(0, `network error: ${(cause as Error).message}`);
  }
  const body = (await resp.json().catch(() => ({}))) as Record<string, unknown>;
  if (!resp.ok) {
    const detail = typeof body.error === "string" ? body.error : resp.statusText;
    throw new ApiError(resp.status, detail);
  }
  return body as T;
}

export const api = {
  health: (signal?: AbortSignal) =>
    getJson<{ status: string }>("/health", signal),
  listTraces: (signal?: AbortSignal) =>
    getJson<{ traces: TraceSummary[] }>("/traces", signal).then((r) => r.traces),
  getTrace: (id: string, signal?: AbortSignal) =>
    getJson<Trace>(`/traces/${encodeURIComponent(id)}`, signal),
  replay: (id: string, mode = "reconstructive", signal?: AbortSignal) =>
    getJson<ReplaySession>(
      `/traces/${encodeURIComponent(id)}/replay?mode=${encodeURIComponent(mode)}`,
      signal,
    ),
  rca: (id: string, signal?: AbortSignal) =>
    getJson<RcaReport>(`/traces/${encodeURIComponent(id)}/rca`, signal),
  diff: (left: string, right: string, signal?: AbortSignal) =>
    getJson<TraceDiff>(
      `/diff?left=${encodeURIComponent(left)}&right=${encodeURIComponent(right)}`,
      signal,
    ),
  listSnapshots: (signal?: AbortSignal) =>
    getJson<{ snapshots: SnapshotSummary[] }>("/snapshots", signal).then(
      (r) => r.snapshots,
    ),
  getSnapshot: (id: string, signal?: AbortSignal) =>
    getJson<Record<string, unknown>>(`/snapshots/${encodeURIComponent(id)}`, signal),
};

export type Api = typeof api;
