// Screen 8 — Settings: API health probe and environment info. Read-only; the
// store path and redaction are owned by the SDK/server, not the UI.
import { api } from "../api/client";
import { useApi } from "../api/useApi";
import { Async } from "../components/States";

export function Settings() {
  const health = useApi<{ status: string }>((s) => api.health(s), []);
  return (
    <section>
      <h1>Settings</h1>
      <div className="panel" style={{ marginBottom: "var(--space-4)" }}>
        <h3>API connection</h3>
        <Async state={health} empty="No response.">
          {(h) => (
            <p>
              Status:{" "}
              <span style={{ color: h.status === "ok" ? "var(--ok)" : "var(--error)" }}>
                {h.status}
              </span>{" "}
              · endpoint <span className="mono">/api</span>
            </p>
          )}
        </Async>
        <p className="muted" style={{ marginBottom: 0 }}>
          Start the API with <span className="mono">agent-recorder-server --path .agent-recorder</span>.
        </p>
      </div>
      <div className="panel">
        <h3>About</h3>
        <p className="muted" style={{ marginBottom: 0 }}>
          Read-only console over the agent-recorder use cases (record, replay, diff,
          snapshot, RCA). Authentication, retention and multi-user controls arrive in
          Phase 7 (Enterprise).
        </p>
      </div>
    </section>
  );
}
