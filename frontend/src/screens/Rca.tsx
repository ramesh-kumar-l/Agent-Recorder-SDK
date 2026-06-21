// Screen 7 — Root Cause: outcome, decision path and findings for a trace.
import { api } from "../api/client";
import type { Finding, RcaReport } from "../api/types";
import { useApi } from "../api/useApi";
import { Async } from "../components/States";
import { StatusBadge } from "../components/StatusBadge";
import { TracePicker, useSelectedTrace } from "../components/TracePicker";

const SEV_COLOR: Record<string, string> = {
  info: "var(--info)",
  warning: "var(--warn)",
  error: "var(--error)",
  critical: "var(--critical)",
};

function FindingCard({ f }: { f: Finding }) {
  const color = SEV_COLOR[f.severity] ?? "var(--text-muted)";
  return (
    <div
      className="panel"
      style={{ borderLeft: `3px solid ${color}`, marginBottom: "var(--space-2)" }}
    >
      <div className="row" style={{ justifyContent: "space-between" }}>
        <strong className="mono" style={{ fontSize: 12.5 }}>
          {f.code}
        </strong>
        <span style={{ color, fontSize: 12 }}>{f.severity}</span>
      </div>
      <div className="muted" style={{ marginTop: 4 }}>
        {f.summary}
      </div>
    </div>
  );
}

function Report({ report }: { report: RcaReport }) {
  return (
    <div>
      <div className="panel" style={{ marginBottom: "var(--space-4)" }}>
        <div className="row" style={{ justifyContent: "space-between" }}>
          <h3 style={{ margin: 0 }}>Outcome</h3>
          <StatusBadge status={report.status} />
        </div>
        <p style={{ marginBottom: 0 }}>{report.summary}</p>
        {report.root_cause && (
          <p style={{ color: "var(--error)", marginBottom: 0 }}>
            Root cause: <span className="mono">{report.root_cause.name}</span> —{" "}
            {report.root_cause.summary}
          </p>
        )}
      </div>
      <div className="row" style={{ alignItems: "flex-start", gap: "var(--space-5)" }}>
        <div style={{ flex: 1 }}>
          <h3>Decision path</h3>
          <ol style={{ listStyle: "none", margin: 0, padding: 0 }}>
            {report.decision_path.map((s) => (
              <li
                key={s.span_id}
                className="row"
                style={{
                  justifyContent: "space-between",
                  padding: "6px 10px",
                  borderRadius: "var(--radius-sm)",
                  marginBottom: 2,
                  border: "1px solid",
                  borderColor: s.is_failure ? "var(--error)" : "var(--border)",
                }}
              >
                <span className="mono" style={{ fontSize: 12.5 }}>
                  {String(s.index).padStart(2, "0")} · {s.kind} · {s.name}
                </span>
                <StatusBadge status={s.status} />
              </li>
            ))}
          </ol>
        </div>
        <div style={{ width: 340 }}>
          <h3>Findings ({report.findings.length})</h3>
          {report.findings.length === 0 ? (
            <p className="muted">No anomalies detected.</p>
          ) : (
            report.findings.map((f) => <FindingCard key={f.code + f.summary} f={f} />)
          )}
        </div>
      </div>
    </div>
  );
}

export function Rca() {
  const [traceId, setTraceId] = useSelectedTrace();
  const state = useApi<RcaReport | null>(
    (s) => (traceId ? api.rca(traceId, s) : Promise.resolve(null)),
    [traceId],
  );
  return (
    <section>
      <h1>Root Cause Analysis</h1>
      <p className="muted">Why did this run end the way it did?</p>
      <TracePicker value={traceId} onChange={setTraceId} />
      {traceId && (
        <Async state={state} empty="Pick a trace.">
          {(report) => <Report report={report} />}
        </Async>
      )}
    </section>
  );
}
