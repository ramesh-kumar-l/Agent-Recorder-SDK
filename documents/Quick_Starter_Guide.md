# Quick Starter Guide — Agent Recorder SDK

Everything a first-time engineer needs, in one page. If you just cloned this repo
and thought *"what is this and how do I run it?"* — start here.

---

## 1. What is this?

**Agent Recorder** is *"OpenTelemetry for AI Cognition."* It records what your AI
agent does (retrievals, LLM calls, tool calls, decisions), then lets you:

- **Replay** a run deterministically, step by step.
- **Diff** two runs to see exactly what behavior changed.
- **Explain** failures with root-cause analysis (RCA).
- **Snapshot** the agent's context (prompt/tools/env) with PII redacted.
- **Visualize** it all in a web UI, and **export** to OpenTelemetry.

It has **zero runtime dependencies** (pure Python stdlib) and is MIT licensed.

**Why it exists:** agents are non-deterministic, so "run it again and watch" isn't
a debugging strategy. You can't debug what you can't replay — so this records and
replays.

## 2. Install (2 minutes)

Requires **Python ≥ 3.10**. We use [`uv`](https://github.com/astral-sh/uv).

```bash
uv venv
uv pip install -e ".[dev]"      # editable install + dev tools; zero runtime deps
```

No `uv`? Plain pip works too: `python -m venv .venv && pip install -e ".[dev]"`.

Verify:

```bash
uv run python -c "import agent_recorder as ar; print(ar.__version__)"   # 0.1.0
```

## 3. See real data in 30 seconds

The fastest way to understand the tool is to look at ready-made examples:

```bash
python scripts/seed_golden.py        # seeds 10 examples into .agent-recorder/
agent-recorder list                  # see them (newest first)
```

The script prints a `label → trace_id` table and writes
`.agent-recorder/golden_manifest.json`. Copy ids from there for the commands
below. Full guide: [`examples/golden/README.md`](../examples/golden/README.md).

## 4. Record your first trace (10 lines)

```python
import agent_recorder as ar

with ar.record("support-agent.run", input={"q": "where is my order?"}) as t:
    with t.span("retrieval", name="kb.search") as r:
        r.set(source="faq", result_count=2)
    with t.span("llm", name="openai.chat") as llm:
        llm.set(model="gpt-4o", token_usage={"prompt": 312, "completion": 84})
        llm.event("first_token")
    with t.span("decision", name="route") as d:
        d.set(decision_type="route", chosen="bot")
    t.set_output(answer="Your order ships tomorrow.")

print("recorded", t.trace_id)
```

Capture is **fail-safe**: if anything inside raises, the SDK records the error
(span status → `error`) and re-raises — it never swallows or alters your
exceptions.

## 5. The mental model

- **Trace** = one agent run (the aggregate). Has `input`, `output`, `status`,
  `spans`, and rolled-up `totals` (tokens/cost/duration).
- **Span** = one unit of work inside the run. Has a **kind**, a `name`, a
  `status`, `attributes`, and optional `events`.
- **Span kinds:** `llm`, `tool`, `retrieval`, `decision`, `memory`, `agent`,
  `custom`.
- **Status:** `ok`, `error`, `cancelled`, `timeout`.
- **IDs are ULIDs** — 26 chars, time-sortable, so `list` is newest-first for free.
- Nesting: a span opened inside another `with` block becomes its child
  automatically.

## 6. Where does my data live?

By default, in `./.agent-recorder/`:

```
.agent-recorder/
├── traces/<ulid>.json      # one human-readable JSON file per trace
├── snapshots/<ulid>.json   # context snapshots (if used)
└── audit.jsonl             # audit log (if enabled)
```

Writes are atomic (temp file + rename), so you never get a half-written trace.
Change the location with `ar.configure(path="...")` or the CLI's `--path`.

## 7. The CLI

> ⚠️ `--path` is a **global** option — put it **before** the subcommand:
> `agent-recorder --path .agent-recorder list`.

```bash
agent-recorder list                         # list traces (newest first)
agent-recorder show   <trace_id>            # full trace as JSON
agent-recorder export <trace_id> --out t.json
agent-recorder replay <trace_id>            # reconstructed step-by-step session
agent-recorder diff   <left_id> <right_id>  # baseline vs candidate
agent-recorder rca    <trace_id>            # why it ended as it did
agent-recorder snapshots                    # list context snapshots
agent-recorder snapshot <snapshot_id>       # one snapshot as JSON
# Enterprise:
agent-recorder erase <trace_id>             # GDPR right-to-erasure
agent-recorder retention-sweep              # delete expired data
agent-recorder compliance-export out.zip    # bundle traces + audit
agent-recorder audit                        # print audit log
agent-recorder keygen                       # generate a Fernet key
```

Run `agent-recorder <cmd> --help` for per-command options.

## 8. Replay / Diff / RCA / Snapshot in Python

```python
ar.replay(trace_id)                 # ReplaySession (deterministic)
cur = ar.replay_cursor(trace_id)    # step through: cur.next(), cur.state, ...
ar.diff(baseline_id, candidate_id)  # TraceDiff: unchanged/modified/added/removed/moved
ar.rca(trace_id)                    # RcaReport: root_cause + decision_path + findings

from agent_recorder.domain.snapshot import PromptContext, PromptMessage, ToolSpec
ar.snapshot("support-agent.run",
            prompt=PromptContext(system="...", messages=(PromptMessage("user","hi"),)),
            tools=[ToolSpec("order_lookup", version="1.0")],
            env={"model": "gpt-4o"})
```

## 9. Run the web UI

```bash
agent-recorder-server --path .agent-recorder --port 8787     # stdlib HTTP API
# in another shell:
cd frontend && npm install && npm run dev                    # React UI (dark)
```

API routes (all JSON unless noted):

| Method | Route | Purpose |
|--------|-------|---------|
| GET | `/api/health` | liveness (public) |
| GET | `/metrics` | Prometheus metrics (public, text) |
| GET | `/api/traces` | list traces |
| GET | `/api/traces/{id}` | one trace |
| GET | `/api/traces/{id}/replay` | replay session |
| GET | `/api/traces/{id}/rca` | RCA report |
| GET | `/api/diff?left=..&right=..` | diff two traces |
| GET | `/api/snapshots`, `/api/snapshots/{id}` | snapshots |
| GET/DELETE/POST | `/api/audit`, `/api/traces/{id}`, `/api/admin/...` | enterprise (RBAC) |

```bash
curl -s http://127.0.0.1:8787/api/traces
curl -s http://127.0.0.1:8787/metrics
```

## 10. Configuration & optional extras

```python
ar.configure(
    store="local-json",       # or "sqlite" / "postgres"
    path=".agent-recorder",
    redact=["email"],          # PII redacted BEFORE persistence
    sampling=1.0,              # 0.0–1.0
    export=["json"],          # add "otlp-json" + otel_endpoint for OpenTelemetry
)
```

Heavy features are **optional, lazy-imported** extras (core stays zero-dep):

```bash
uv pip install -e ".[encryption]"   # Fernet encryption-at-rest
uv pip install -e ".[postgres]"     # Postgres store
uv pip install -e ".[s3]"           # S3 blob offload
uv pip install -e ".[enterprise]"   # all of the above
```

Production ops: multi-tenant isolation (`multi_tenant_enabled`, `X-Tenant-Id`
header), per-principal rate limiting (`rate_limit_rps` → HTTP 429 + `Retry-After`),
`/metrics`, and Helm/k8s manifests under [`deploy/`](../deploy).

## 11. Develop & test

```bash
uv run ruff check sdk tests        # lint
uv run mypy --strict               # types
uv run pytest                      # all 293 tests
uv run pytest tests/benchmark/     # performance gates
```

## 12. Repo map

| Path | What's there |
|------|--------------|
| `sdk/agent_recorder/` | the package: `domain/`, `ports/`, `adapters/`, `application/`, `api/`, `cli/`, `server/`, `serialization/`, `redaction/` |
| `examples/` | runnable demos + `golden/` examples |
| `scripts/seed_golden.py` | seed 10 golden examples |
| `tests/` | unit / integration / property / benchmark / golden |
| `adrs/` | architecture decision records |
| `documents/` | this guide + the strategy/leverage artifacts |
| `blog_series/` | the published-ready blog posts |
| `frontend/` | React UI |
| `deploy/` | Helm chart + k8s manifests |
| `project-memory-bank/` | vision, domain models, roadmap, status |

## 13. FAQ / troubleshooting

- **`ModuleNotFoundError: agent_recorder`** — activate the venv, or use
  `uv run <cmd>`. Tests add `sdk/` to the path automatically.
- **`unrecognized arguments: --path`** — `--path` goes *before* the subcommand.
- **Will recording slow my agent down?** No — capture is < 50 µs/span (CI-gated),
  a fraction of a percent of any real LLM/tool call.
- **Does it send my prompts anywhere?** No. Storage is local by default and PII is
  redacted before persistence. Nothing leaves your machine unless you configure an
  exporter.
- **What's "SCP"?** The Semantic Control Plane — a *separate* system that owns
  memory/trust/governance. Agent Recorder only stores **references** to it, never
  its content.

## 14. Where to go next

- Read the [Quick examples](../examples/golden/README.md) and run the demos.
- Skim the [Architecture doc](02-architecture-document.md) and the
  [ADRs](03-adr-collection.md).
- For the deeper story, the [blog series](../blog_series) walks through every phase.

Welcome aboard. Record something, break it, then `rca` it. 🎥
