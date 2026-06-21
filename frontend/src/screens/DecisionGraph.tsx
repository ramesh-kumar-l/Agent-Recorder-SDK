// Screen 5 — Decision Graph: parent/child span tree of the execution, with the
// RCA failure node highlighted when available.
import { api } from "../api/client";
import type { RcaReport, Span, Trace } from "../api/types";
import { useApi } from "../api/useApi";
import { Async } from "../components/States";
import { StatusBadge } from "../components/StatusBadge";
import { TracePicker, useSelectedTrace } from "../components/TracePicker";

function childrenOf(spans: Span[], parent: string | null): Span[] {
  return spans.filter((s) => s.parent_span_id === parent);
}

function Node({
  span,
  spans,
  failureId,
  depth,
}: {
  span: Span;
  spans: Span[];
  failureId: string | null;
  depth: number;
}) {
  const isFailure = span.span_id === failureId;
  return (
    <div style={{ marginLeft: depth * 18 }}>
      <div
        className="row"
        style={{
          justifyContent: "space-between",
          padding: "6px 10px",
          margin: "3px 0",
          borderRadius: "var(--radius-sm)",
          border: "1px solid",
          borderColor: isFailure ? "var(--error)" : "var(--border)",
          background: isFailure ? "color-mix(in srgb, var(--error) 12%, transparent)" : "var(--bg-panel)",
        }}
      >
        <span className="mono" style={{ fontSize: 12.5 }}>
          {depth > 0 ? "└ " : ""}
          {span.kind} · {span.name}
          {isFailure && <span style={{ color: "var(--error)" }}> ◀ root cause</span>}
        </span>
        <StatusBadge status={span.status} />
      </div>
      {childrenOf(spans, span.span_id).map((c) => (
        <Node key={c.span_id} span={c} spans={spans} failureId={failureId} depth={depth + 1} />
      ))}
    </div>
  );
}

export function DecisionGraph() {
  const [traceId, setTraceId] = useSelectedTrace();
  const trace = useApi<Trace | null>(
    (s) => (traceId ? api.getTrace(traceId, s) : Promise.resolve(null)),
    [traceId],
  );
  const rca = useApi<RcaReport | null>(
    (s) => (traceId ? api.rca(traceId, s) : Promise.resolve(null)),
    [traceId],
  );
  const failureId = rca.data?.root_cause?.span_id ?? null;
  return (
    <section>
      <h1>Decision Graph</h1>
      <p className="muted">Span hierarchy; the RCA root cause is flagged in red.</p>
      <TracePicker value={traceId} onChange={setTraceId} />
      {traceId && (
        <Async state={trace} empty="Pick a trace.">
          {(t) => (
            <div className="panel">
              {childrenOf(t.spans, null).map((root) => (
                <Node key={root.span_id} span={root} spans={t.spans} failureId={failureId} depth={0} />
              ))}
            </div>
          )}
        </Async>
      )}
    </section>
  );
}
