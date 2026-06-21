# 13 — API Contracts

Public surface must be tiny and obvious (<10-min adoption). Stability via explicit contracts.

## Python SDK — primary facade
```python
import agent_recorder as ar

# 1. Zero-config recording (context manager)
with ar.record("support-agent.run") as trace:
    span = trace.span("llm", name="openai.chat")
    ...  # span.set(...), span.end()

# 2. Decorator
@ar.record_fn(name="my_agent")
def run(user_input): ...

# 3. Vendor auto-instrumentation (Phase 1+)
ar.instrument("openai")          # patches client to emit llm spans
ar.instrument("anthropic")
ar.instrument("langgraph")       # crewai, llamaindex, gemini ...
```

## Configuration contract
```python
ar.configure(
    store="local-json",          # local-json | sqlite | s3 | postgres
    path=".agent-recorder",
    redact=["email", "api_key"], # detectors + field paths
    export=["json"],             # json | otel
    sampling=1.0,
)
```

## Core operations (application layer)
| Use case | Signature (conceptual) | Phase |
|---|---|---|
| Record | `RecordExecution(input, ...) -> Trace` | 1 |
| Export | `export(trace_id, fmt) -> bytes` | 1 |
| Replay | `replay(trace_id, mode) -> ReplaySession` | 2 |
| Diff | `diff(left_id, right_id) -> Diff` | 3 |
| Snapshot | `snapshot(scope) -> Snapshot` | 4 |
| RCA | `rca(trace_id) -> RcaReport` | 5 |

## Contract rules
- **Semantic versioning**; no breaking changes to public API (additive only).
- Domain objects are **immutable** and serialize to the v1 schema. See [[06-trace-model]].
- Errors are typed (`RecorderError` hierarchy); the SDK **never crashes the host agent** — capture failures degrade to warnings.
- Ports (storage, scp, export) are documented interfaces for third-party adapters. See [[02-system-architecture]].

## CLI contract (Phase 1+)
```
agent-recorder list
agent-recorder show <trace_id>
agent-recorder export <trace_id> --format json
agent-recorder replay <trace_id>          # Phase 2
agent-recorder diff <a> <b>               # Phase 3
```

## HTTP API (Phase 6/7)
REST/JSON over the same use cases; feeds the visualization platform. See [[14-ui-design-system]].

See also: [[05-domain-model]], [[15-testing-strategy]].
