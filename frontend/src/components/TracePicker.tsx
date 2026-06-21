// Shared control: pick a trace id, persisted in the URL (?trace=) so screens
// are linkable and refresh-safe. Used by Timeline, Replay, Graph and RCA.
import { useSearchParams } from "react-router-dom";
import { api } from "../api/client";
import type { TraceSummary } from "../api/types";
import { useApi } from "../api/useApi";

export function useSelectedTrace(): [string | null, (id: string) => void] {
  const [params, setParams] = useSearchParams();
  const current = params.get("trace");
  const set = (id: string) => {
    const next = new URLSearchParams(params);
    next.set("trace", id);
    setParams(next, { replace: true });
  };
  return [current, set];
}

export function TracePicker({
  value,
  onChange,
  label = "Trace",
}: {
  value: string | null;
  onChange: (id: string) => void;
  label?: string;
}) {
  const state = useApi<TraceSummary[]>((s) => api.listTraces(s), []);
  return (
    <label className="row" style={{ marginBottom: "var(--space-4)" }}>
      <span className="muted">{label}</span>
      <select
        value={value ?? ""}
        onChange={(e) => onChange(e.target.value)}
        aria-label={label}
        style={{ minWidth: 320 }}
      >
        <option value="" disabled>
          {state.loading ? "Loading…" : "Select a trace…"}
        </option>
        {(state.data ?? []).map((t) => (
          <option key={t.trace_id} value={t.trace_id}>
            {t.name} · {t.status} · {t.trace_id.slice(0, 10)}…
          </option>
        ))}
      </select>
    </label>
  );
}
