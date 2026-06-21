// Screen 1 — Trace Explorer: the landing list of recorded traces.
import { Link } from "react-router-dom";
import { api } from "../api/client";
import type { TraceSummary } from "../api/types";
import { useApi } from "../api/useApi";
import { Async, EmptyState } from "../components/States";
import { StatusBadge } from "../components/StatusBadge";

export function TraceExplorer() {
  const state = useApi<TraceSummary[]>((s) => api.listTraces(s), []);
  return (
    <section>
      <h1>Trace Explorer</h1>
      <p className="muted">Recorded agent executions, newest first.</p>
      <Async
        state={state}
        empty={<EmptyState>No traces recorded yet. Run an agent with ar.record(…).</EmptyState>}
      >
        {(traces) =>
          traces.length === 0 ? (
            <EmptyState>No traces recorded yet.</EmptyState>
          ) : (
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead>
                <tr style={{ textAlign: "left", color: "var(--text-muted)" }}>
                  <th style={th}>Trace</th>
                  <th style={th}>Status</th>
                  <th style={th}>Spans</th>
                  <th style={th}>Duration</th>
                  <th style={th}>Started</th>
                </tr>
              </thead>
              <tbody>
                {traces.map((t) => (
                  <tr key={t.trace_id} style={{ borderTop: "1px solid var(--border)" }}>
                    <td style={td}>
                      <Link to={`/timeline?trace=${t.trace_id}`}>{t.name}</Link>
                      <div className="mono muted" style={{ fontSize: 11 }}>
                        {t.trace_id}
                      </div>
                    </td>
                    <td style={td}>
                      <StatusBadge status={t.status} />
                    </td>
                    <td style={td}>{t.span_count}</td>
                    <td style={td}>{t.duration_ms.toFixed(1)} ms</td>
                    <td style={{ ...td, color: "var(--text-muted)" }}>{t.started_at}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )
        }
      </Async>
    </section>
  );
}

const th: React.CSSProperties = { padding: "8px 10px", fontWeight: 500, fontSize: 12 };
const td: React.CSSProperties = { padding: "10px" };
