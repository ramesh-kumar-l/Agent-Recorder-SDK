// TypeScript mirrors of the Python wire-form dicts. Only the fields the UI
// reads are typed strictly; open-ended payloads stay as JsonValue.

export type JsonValue =
  | string
  | number
  | boolean
  | null
  | JsonValue[]
  | { [key: string]: JsonValue };

export type Status = "ok" | "error" | "timeout" | "cancelled" | "running" | string;

export interface TraceSummary {
  trace_id: string;
  name: string;
  status: Status;
  started_at: string;
  ended_at: string | null;
  duration_ms: number;
  span_count: number;
}

export interface SpanError {
  type: string;
  message: string | null;
  stack: string | null;
}

export interface Span {
  span_id: string;
  parent_span_id: string | null;
  kind: string;
  name: string;
  started_at: string;
  ended_at: string | null;
  status: Status;
  attributes: Record<string, JsonValue>;
  events: { ts: string; name: string; data: Record<string, JsonValue> }[];
  error: SpanError | null;
}

export interface Trace extends TraceSummary {
  schema_version: string;
  input: Record<string, JsonValue>;
  output: Record<string, JsonValue>;
  metadata: Record<string, JsonValue>;
  attributes: Record<string, JsonValue>;
  spans: Span[];
  totals: {
    tokens: { prompt: number; completion: number; total: number };
    cost: { amount: number; currency: string; source: string };
    duration_ms: number;
  };
}

export interface ReplayStep {
  index: number;
  span_id: string;
  kind: string;
  name: string;
  status: Status;
}

export interface ReplaySession {
  trace_id: string;
  mode: string;
  steps: ReplayStep[];
}

export interface Finding {
  code: string;
  severity: "info" | "warning" | "error" | "critical" | string;
  summary: string;
  span_id: string | null;
  detail: Record<string, JsonValue>;
}

export interface DecisionStep {
  index: number;
  span_id: string;
  kind: string;
  name: string;
  status: Status;
  is_failure: boolean;
}

export interface RcaReport {
  rca_id: string;
  trace_id: string;
  status: Status;
  summary: string;
  root_cause: { span_id: string; kind: string; name: string; summary: string } | null;
  decision_path: DecisionStep[];
  findings: Finding[];
}

export interface SpanDiff {
  change: "unchanged" | "modified" | "added" | "removed" | "moved" | string;
  path: string;
  name: string;
  kind: string;
}

export interface TraceDiff {
  left_trace_id: string;
  right_trace_id: string;
  summary: Record<string, JsonValue>;
  spans: SpanDiff[];
}

export interface SnapshotSummary {
  snapshot_id: string;
  scope: string;
  scopes: string[];
}
