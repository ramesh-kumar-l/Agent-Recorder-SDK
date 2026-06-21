# Agent Recorder SDK

**OpenTelemetry for AI Cognition** — record, replay, diff and explain *why* AI
agents do what they do.

Agent Recorder is the observability / replayability / explainability layer for
AI agents. It is **not** another agent framework, and it does **not** reimplement
the Semantic Control Plane (SCP) — it integrates with SCP behind explicit ports.
SCP answers *"what does the system know?"*; Agent Recorder answers *"why did the
system do that?"*

> Status: **Phase 6 — Visualization Platform.** Record complete execution traces
> to local JSON (redacting sensitive data before persistence), deterministically
> **replay** them step by step, **diff** two runs to spot regressions,
> **snapshot** the agent's context state (prompt / memory-ref / policy / tools /
> env), and **explain** why a run ended as it did (root cause + decision path +
> findings). Inspect everything via the CLI, a stdlib **HTTP API**, or the
> dark-first **React UI** (8 screens). Enterprise controls (Phase 7) are on the
> [roadmap](project-memory-bank/04-roadmap.md).

## Why

You can't debug what you can't replay. Agent Recorder captures every step an
agent takes — prompts, tool calls, retrievals, decisions, token usage, cost — as
an immutable, schema-versioned, OpenTelemetry-compatible trace.

## Install

```bash
uv venv && uv pip install -e ".[dev]"   # from a clone
```

The SDK has **zero runtime dependencies** (pure stdlib).

## Quickstart

```python
import agent_recorder as ar

ar.configure(redact=["email"])  # optional; default store is .agent-recorder/

with ar.record("support-agent.run", input={"question": "Where is my order?"}) as trace:
    with trace.span("llm", name="openai.chat") as llm:
        llm.set(provider="openai", model="gpt-4o",
                token_usage={"prompt": 312, "completion": 84})
    trace.set_output(answer="Your order ships tomorrow.")

print(trace.trace_id)
```

```bash
agent-recorder list                # list recorded traces (newest first)
agent-recorder show <trace_id>     # print a trace as JSON
agent-recorder export <trace_id>   # export to stdout or --out file
agent-recorder replay <trace_id>   # deterministic step-by-step replay session
agent-recorder diff <a> <b>        # diff two traces (baseline vs candidate)
agent-recorder snapshots           # list captured context snapshots
agent-recorder snapshot <id>       # print a context snapshot as JSON
agent-recorder rca <trace_id>      # explain why a trace ended as it did
```

Replay in code:

```python
cursor = ar.replay_cursor(trace_id)   # or ar.replay(trace_id) for the full session
while (step := cursor.next()) is not None:
    print(step.index, step.kind.value, step.name, cursor.state()["tokens"]["total"])
```

Diff two runs in code:

```python
diff = ar.diff(baseline_trace_id, candidate_trace_id)
print(diff.summary)                   # added/removed/modified/moved/unchanged counts
for d in diff.changed_spans():
    print(d.change.value, d.kind.value, d.name, d.field_deltas)
```

Capture the agent's context state (memory and policy are stored as **references
only** — never SCP content; PII is redacted before persistence):

```python
from agent_recorder import PromptContext, PromptMessage, MemoryRef, ToolSpec

snap = ar.snapshot(
    "support-agent.run",
    prompt=PromptContext(messages=(PromptMessage("user", "Where is my order?"),)),
    memory_refs=[MemoryRef("policy-faq", "v12")],
    tools=[ToolSpec("order_lookup", version="1.0")],
    env={"model": "gpt-4o", "temperature": 0.2},
)
print(snap.snapshot_id, [s.value for s in snap.populated_scopes])
```

Explain *why* a run ended as it did (root cause + decision path + findings):

```python
report = ar.rca(trace_id)
print(report.summary)
if report.root_cause:
    print("root cause:", report.root_cause.summary)
for f in report.findings:
    print(f.severity.value, f.code, f.summary)
```

See [`examples/quickstart.py`](examples/quickstart.py),
[`examples/replay_demo.py`](examples/replay_demo.py),
[`examples/diff_demo.py`](examples/diff_demo.py),
[`examples/snapshot_demo.py`](examples/snapshot_demo.py) and
[`examples/rca_demo.py`](examples/rca_demo.py) for fuller demos.

## Visualization (Phase 6)

A read-only HTTP API and a dark-first React UI sit over the same use cases.

```bash
python scripts/seed_store.py .agent-recorder   # optional: representative data
agent-recorder-server --path .agent-recorder   # stdlib API on :8787 (zero deps)

cd frontend && npm install && npm run dev       # UI on :5173 (proxies /api)
```

The API is read-only JSON: `GET /api/traces`, `/api/traces/{id}`,
`/api/traces/{id}/replay`, `/api/traces/{id}/rca`, `/api/diff?left=&right=`,
`/api/snapshots`, `/api/snapshots/{id}`, `/api/health`. The UI has eight screens
(Trace Explorer, Timeline, Replay, Context Inspector, Decision Graph, Diff, Root
Cause, Settings). See [`frontend/README.md`](frontend/README.md) and ADR-0008.

## How it works

```
record() ── ActiveTrace/ActiveSpan ──▶ Trace/Span (immutable)
                                          │
                          Redactor (PII removed before persistence)
                                          │
                       TraceStore (LocalJSONStore)  +  Exporter (JSON)
```

- **Hexagonal architecture**: domain is pure; storage, export, SCP and time are
  ports with swappable adapters.
- **Safe by default**: PII/secret redaction runs before anything is written, and
  the SDK never crashes the host agent — capture failures degrade to warnings.
- **Deterministic core**: ULID ids and injectable `Clock`/`IdGen` make traces
  byte-stable under test (foundation for replay & diff).

## Documentation

- Architecture & design: [`project-memory-bank/`](project-memory-bank/)
  (start at `00-project-vision.md`).
- Decisions: [`adrs/`](adrs/).
- Current status & exit criteria:
  [`project-memory-bank/implementation-status.md`](project-memory-bank/implementation-status.md).

## Development

```bash
uv run ruff check sdk tests
uv run mypy
uv run pytest
```

## License

MIT — see [LICENSE](LICENSE).
