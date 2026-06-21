// Screen 6 — Diff: compare a baseline and candidate trace.
import { api } from "../api/client";
import type { SpanDiff, TraceDiff } from "../api/types";
import { useApi } from "../api/useApi";
import { JsonView } from "../components/JsonView";
import { Async } from "../components/States";
import { TracePicker, useSelectedTrace } from "../components/TracePicker";
import { useSearchParams } from "react-router-dom";

const CHANGE_COLOR: Record<string, string> = {
  unchanged: "var(--text-faint)",
  modified: "var(--warn)",
  added: "var(--ok)",
  removed: "var(--error)",
  moved: "var(--moved)",
};

function DiffRow({ d }: { d: SpanDiff }) {
  return (
    <div
      className="row"
      style={{
        justifyContent: "space-between",
        padding: "6px 10px",
        borderTop: "1px solid var(--border)",
      }}
    >
      <span className="mono" style={{ fontSize: 12.5 }}>
        {d.kind} · {d.name}
      </span>
      <span style={{ color: CHANGE_COLOR[d.change] ?? "var(--text-muted)", fontSize: 12 }}>
        {d.change}
      </span>
    </div>
  );
}

export function Diff() {
  const [left, setLeft] = useSelectedTrace();
  const [params, setParams] = useSearchParams();
  const right = params.get("right");
  const setRight = (id: string) => {
    const next = new URLSearchParams(params);
    next.set("right", id);
    setParams(next, { replace: true });
  };
  const ready = Boolean(left && right);
  const state = useApi<TraceDiff | null>(
    (s) => (left && right ? api.diff(left, right, s) : Promise.resolve(null)),
    [left, right],
  );
  return (
    <section>
      <h1>Diff</h1>
      <p className="muted">Baseline (left) vs candidate (right).</p>
      <TracePicker value={left} onChange={setLeft} label="Baseline" />
      <TracePicker value={right} onChange={setRight} label="Candidate" />
      {ready && (
        <Async state={state} empty="Pick both traces.">
          {(diff) => (
            <div className="row" style={{ alignItems: "flex-start", gap: "var(--space-5)" }}>
              <div className="panel" style={{ flex: 1 }}>
                <h3>Spans</h3>
                {diff.spans.map((d) => (
                  <DiffRow key={`${d.path}:${d.name}`} d={d} />
                ))}
              </div>
              <div style={{ width: 340 }}>
                <h3>Summary</h3>
                <JsonView value={diff.summary} />
              </div>
            </div>
          )}
        </Async>
      )}
    </section>
  );
}
