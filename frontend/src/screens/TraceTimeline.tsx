// Screen 2 — Timeline: spans of a trace as a proportional waterfall.
import { useState } from "react";
import { api } from "../api/client";
import type { Span, Trace } from "../api/types";
import { useApi } from "../api/useApi";
import { JsonView } from "../components/JsonView";
import { Async } from "../components/States";
import { StatusBadge } from "../components/StatusBadge";
import { TracePicker, useSelectedTrace } from "../components/TracePicker";

function spanColor(status: string): string {
  if (status === "error" || status === "timeout") return "var(--error)";
  if (status === "cancelled") return "var(--text-faint)";
  return "var(--accent)";
}

function Waterfall({ trace }: { trace: Trace }) {
  const [selected, setSelected] = useState<Span | null>(null);
  const times = trace.spans
    .map((s) => Date.parse(s.started_at))
    .filter((n) => !Number.isNaN(n));
  const start = times.length ? Math.min(...times) : 0;
  const ends = trace.spans
    .map((s) => Date.parse(s.ended_at ?? s.started_at))
    .filter((n) => !Number.isNaN(n));
  const span = Math.max(1, (ends.length ? Math.max(...ends) : start) - start);

  return (
    <div className="row" style={{ alignItems: "flex-start", gap: "var(--space-5)" }}>
      <div style={{ flex: 1 }}>
        {trace.spans.map((s) => {
          const begin = Date.parse(s.started_at) - start;
          const width = (Date.parse(s.ended_at ?? s.started_at) - begin - start) / span;
          return (
            <button
              key={s.span_id}
              onClick={() => setSelected(s)}
              style={{
                display: "block",
                width: "100%",
                textAlign: "left",
                background: "transparent",
                border: "none",
                padding: "4px 0",
              }}
            >
              <div className="row" style={{ justifyContent: "space-between" }}>
                <span className="mono" style={{ fontSize: 12 }}>
                  {s.kind} · {s.name}
                </span>
                <StatusBadge status={s.status} />
              </div>
              <div
                style={{
                  height: 8,
                  marginTop: 3,
                  marginLeft: `${(begin / span) * 100}%`,
                  width: `${Math.max(2, width * 100)}%`,
                  background: spanColor(s.status),
                  borderRadius: 3,
                }}
              />
            </button>
          );
        })}
      </div>
      <aside style={{ width: 360, flexShrink: 0 }}>
        <h3>Span detail</h3>
        {selected ? (
          <JsonView value={selected} />
        ) : (
          <p className="muted">Select a span to inspect its attributes.</p>
        )}
      </aside>
    </div>
  );
}

export function TraceTimeline() {
  const [traceId, setTraceId] = useSelectedTrace();
  const state = useApi<Trace | null>(
    (s) => (traceId ? api.getTrace(traceId, s) : Promise.resolve(null)),
    [traceId],
  );
  return (
    <section>
      <h1>Timeline</h1>
      <TracePicker value={traceId} onChange={setTraceId} />
      {traceId && (
        <Async state={state} empty="Pick a trace.">
          {(trace) => <Waterfall trace={trace} />}
        </Async>
      )}
    </section>
  );
}
