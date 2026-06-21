# Examples

| File | Shows |
|---|---|
| `quickstart.py` | Record a multi-span agent run (retrieval → llm → decision) with token/cost roll-up and email redaction. |

```bash
python examples/quickstart.py
agent-recorder list
agent-recorder show <trace_id>
```

Traces are written to `.agent-recorder/traces/<trace_id>.json` — open one in any
editor; it is plain, human-readable JSON.
