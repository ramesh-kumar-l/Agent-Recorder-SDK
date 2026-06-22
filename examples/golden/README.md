# Golden Examples

Ten curated agent runs that exercise **every** Agent Recorder capability — record,
replay, diff, RCA, snapshots, totals roll-up, and the HTTP API. They exist so a
first-time reader can see real data in seconds instead of inventing their own.

## 1. Seed them

```bash
# Writes 10 examples into the default store (.agent-recorder/)
python scripts/seed_golden.py

# ...or into a path of your choice
python scripts/seed_golden.py .agent-recorder
```

The script prints a label → id table and writes `<path>/golden_manifest.json`.
Because ids are ULIDs (newly minted each run), **copy the ids from that output**
(or read the manifest) when running the commands below. In the examples we write
`<clean_support_run>` etc. as a stand-in for the real id.

```jsonc
// .agent-recorder/golden_manifest.json
{
  "clean_support_run":  "01KVQ…",
  "improved_candidate": "01KVQ…",
  "failing_tool":       "01KVQ…",
  ...
}
```

## 2. The ten examples

| # | Label | Scenario | What it proves | How to view it |
|---|-------|----------|----------------|----------------|
| 1 | `clean_support_run` | retrieval → llm → decision, all OK | Baseline trace; totals roll-up (tokens/cost) | `show`, `replay` |
| 2 | `improved_candidate` | Same shape, cheaper model, fewer tokens | The **diff** target vs #1 | `diff` |
| 3 | `failing_tool` | Tool raises `RuntimeError` → `error` | **RCA** finds the root-cause span | `rca` |
| 4 | `empty_retrieval` | Retrieval returns 0 results | RCA **finding** without an outright failure | `rca` |
| 5 | `multi_agent` | Orchestrator → {plan, search, synthesize} | Nested span tree; deep replay | `replay` |
| 6 | `high_cost` | 48k-token Opus call | Cost/token totals at scale | `show` |
| 7 | `timeout` | Tool span ends `timeout` | Non-error terminal statuses | `show` |
| 8 | `handoff_decision` | Decision routes bot → human | `decision`-kind attributes | `show` |
| 9 | `long_pipeline` | 8-step workflow under one agent | Replay step-through depth | `replay` |
| 10 | `context_snapshot` | prompt/memory/policy/tools/env | **Snapshots** (refs, not SCP content) | `snapshots` |

## 3. Verify from the CLI

`--path` is a **global** flag — it goes *before* the subcommand.

```bash
agent-recorder --path .agent-recorder list                       # all 10 (newest first)
agent-recorder --path .agent-recorder show     <clean_support_run>
agent-recorder --path .agent-recorder replay   <long_pipeline>
agent-recorder --path .agent-recorder rca      <failing_tool>     # root cause + findings
agent-recorder --path .agent-recorder rca      <empty_retrieval>  # finding, status ok
agent-recorder --path .agent-recorder diff     <clean_support_run> <improved_candidate>
agent-recorder --path .agent-recorder snapshots
```

Expected highlights:

- `rca <failing_tool>` → `root_cause` = tool `order_lookup` (`RuntimeError`), the
  third step in `decision_path` flagged `is_failure: true`.
- `diff <clean_support_run> <improved_candidate>` → `modified: 2`, `unchanged: 1`,
  `token_delta: -156`, `cost_delta: -0.0017`.
- `show <timeout>` → the `carrier_api` span has `"status": "timeout"`.

## 4. Verify from the HTTP API / UI

```bash
agent-recorder-server --path .agent-recorder --port 8787
```

```bash
curl -s http://127.0.0.1:8787/api/traces
curl -s http://127.0.0.1:8787/api/traces/<failing_tool>/rca
curl -s "http://127.0.0.1:8787/api/diff?left=<clean_support_run>&right=<improved_candidate>"
curl -s http://127.0.0.1:8787/metrics            # Prometheus counters
```

Or point the React UI at the server (`cd frontend && npm install && npm run dev`)
and browse the same data across all eight screens.

> These examples were run end-to-end (CLI + HTTP API + `/metrics`) during
> authoring; the verification commands above reproduce exactly what was checked.
