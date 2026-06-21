// Screen 4 — Context Inspector: browse context snapshots (what the agent saw).
import { useState } from "react";
import { api } from "../api/client";
import type { SnapshotSummary } from "../api/types";
import { useApi } from "../api/useApi";
import { JsonView } from "../components/JsonView";
import { Async, EmptyState, ErrorState, Spinner } from "../components/States";

function Detail({ id }: { id: string }) {
  const state = useApi<Record<string, unknown>>((s) => api.getSnapshot(id, s), [id]);
  if (state.loading) return <Spinner />;
  if (state.error) return <ErrorState error={state.error} />;
  return state.data ? <JsonView value={state.data} /> : null;
}

export function ContextInspector() {
  const state = useApi<SnapshotSummary[]>((s) => api.listSnapshots(s), []);
  const [selected, setSelected] = useState<string | null>(null);
  return (
    <section>
      <h1>Context Inspector</h1>
      <p className="muted">
        Redacted snapshots of prompt, memory refs, policy, tools and env.
      </p>
      <Async
        state={state}
        empty={<EmptyState>No snapshots captured. Use ar.snapshot(scope, …).</EmptyState>}
      >
        {(snaps) =>
          snaps.length === 0 ? (
            <EmptyState>No snapshots captured yet.</EmptyState>
          ) : (
            <div className="row" style={{ alignItems: "flex-start", gap: "var(--space-5)" }}>
              <ul style={{ listStyle: "none", margin: 0, padding: 0, width: 320 }}>
                {snaps.map((s) => (
                  <li key={s.snapshot_id}>
                    <button
                      onClick={() => setSelected(s.snapshot_id)}
                      style={{
                        width: "100%",
                        textAlign: "left",
                        marginBottom: 4,
                        background:
                          selected === s.snapshot_id ? "var(--accent-soft)" : "var(--bg-panel)",
                      }}
                    >
                      <div>{s.scope}</div>
                      <div className="mono muted" style={{ fontSize: 11 }}>
                        {s.scopes.join(", ") || "—"}
                      </div>
                    </button>
                  </li>
                ))}
              </ul>
              <div style={{ flex: 1 }}>
                {selected ? (
                  <Detail id={selected} />
                ) : (
                  <p className="muted">Select a snapshot to inspect it.</p>
                )}
              </div>
            </div>
          )
        }
      </Async>
    </section>
  );
}
