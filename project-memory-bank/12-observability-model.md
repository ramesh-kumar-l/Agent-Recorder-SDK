# 12 — Observability Model

## Principle
Observability by default. The SDK is itself an observability tool, so it must be exemplary: it emits standard telemetry and maps cleanly onto OpenTelemetry.

## OpenTelemetry alignment
- The Trace/Span model is **OTel-compatible by design**. See [[06-trace-model]].
- `OTelExporter` adapter maps:
  - `Trace` → OTel trace (root span).
  - `Span` → OTel span (kind via attributes: `agent.recorder.kind`).
  - `events[]` → OTel span events.
  - `token_usage`, `cost` → semantic-convention-style attributes (`gen_ai.*` where applicable).
- Bidirectional intent: ingest existing OTel spans as context, and export Recorder traces into any OTel backend (Datadog, Grafana Tempo, Honeycomb).

## Self-observability
- The SDK exposes its own metrics: capture overhead %, dropped spans, redaction counts, store latency, export failures.
- Internal logging is structured and opt-in; never logs raw payloads.

## Semantic conventions (Recorder namespace)
```
agent.recorder.trace_id
agent.recorder.kind          # llm|tool|retrieval|decision|memory|agent|custom
gen_ai.system                # openai|anthropic|gemini|...
gen_ai.request.model
gen_ai.usage.input_tokens / output_tokens
agent.recorder.cost.amount
agent.recorder.redaction.count
```

## Sampling
- Configurable head/tail sampling to control volume at 1M+ traces/day. See [[16-performance-targets]].
- Errors and high-cost traces are always-keep by default.

## Cost attribution
- Per-span token+cost rolls up to trace `totals`; enables cost-by-agent/model/tool analytics (feeds RCA Phase 5).

See also: [[09-storage-model]], [[16-performance-targets]].
