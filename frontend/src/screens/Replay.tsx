// Screen 3 — Replay: deterministic step-through of a reconstructed trace.
import { useEffect, useState } from "react";
import { api } from "../api/client";
import type { ReplaySession } from "../api/types";
import { useApi } from "../api/useApi";
import { Async } from "../components/States";
import { StatusBadge } from "../components/StatusBadge";
import { TracePicker, useSelectedTrace } from "../components/TracePicker";

function Player({ session }: { session: ReplaySession }) {
  const [cursor, setCursor] = useState(0);
  useEffect(() => setCursor(0), [session.trace_id]);
  const total = session.steps.length;
  const step = session.steps[cursor];
  return (
    <div>
      <div className="row" style={{ marginBottom: "var(--space-3)" }}>
        <button onClick={() => setCursor((c) => Math.max(0, c - 1))} disabled={cursor === 0}>
          ‹ Prev
        </button>
        <span className="mono muted">
          step {total === 0 ? 0 : cursor + 1} / {total}
        </span>
        <button
          onClick={() => setCursor((c) => Math.min(total - 1, c + 1))}
          disabled={cursor >= total - 1}
        >
          Next ›
        </button>
      </div>
      <ol style={{ listStyle: "none", margin: 0, padding: 0 }}>
        {session.steps.map((s, i) => (
          <li
            key={s.span_id}
            onClick={() => setCursor(i)}
            style={{
              padding: "8px 10px",
              borderRadius: "var(--radius-sm)",
              cursor: "pointer",
              background: i === cursor ? "var(--accent-soft)" : "transparent",
              border: "1px solid",
              borderColor: i === cursor ? "var(--border-strong)" : "transparent",
              marginBottom: 2,
            }}
          >
            <div className="row" style={{ justifyContent: "space-between" }}>
              <span className="mono" style={{ fontSize: 12.5 }}>
                {String(s.index).padStart(2, "0")} · {s.kind} · {s.name}
              </span>
              <StatusBadge status={s.status} />
            </div>
          </li>
        ))}
      </ol>
      {step && (
        <p className="muted" style={{ marginTop: "var(--space-3)" }}>
          Current: <span className="mono">{step.name}</span> ({step.status})
        </p>
      )}
    </div>
  );
}

export function Replay() {
  const [traceId, setTraceId] = useSelectedTrace();
  const state = useApi<ReplaySession | null>(
    (s) => (traceId ? api.replay(traceId, "reconstructive", s) : Promise.resolve(null)),
    [traceId],
  );
  return (
    <section>
      <h1>Replay</h1>
      <p className="muted">Deterministic reconstruction — step through the run.</p>
      <TracePicker value={traceId} onChange={setTraceId} />
      {traceId && (
        <Async state={state} empty="Pick a trace.">
          {(session) => <Player session={session} />}
        </Async>
      )}
    </section>
  );
}
