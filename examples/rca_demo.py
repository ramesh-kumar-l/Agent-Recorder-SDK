"""Phase 5 demo: record a failing agent run, then explain *why* it failed.

Run with:  python examples/rca_demo.py
"""

from __future__ import annotations

import tempfile

import agent_recorder as ar


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        ar.reset()
        ar.configure(path=tmp)

        try:
            with ar.record("support-agent.run", input={"q": "where is my order?"}) as trace:
                with trace.span("retrieval", name="vector.search") as r:
                    r.set(result_count=0)  # nothing relevant retrieved
                with trace.span("llm", name="openai.chat") as llm:
                    llm.set(model="gpt-4o", token_usage={"prompt": 312, "completion": 20})
                with trace.span("tool", name="order_lookup"):
                    raise RuntimeError("upstream 503 from fulfilment API")
        except RuntimeError:
            pass  # the SDK records the failure; it never suppresses the host error

        report = ar.rca(str(trace.trace_id))

        print(f"trace      : {report.trace_id}")
        print(f"status     : {report.status.value}")
        print(f"summary    : {report.summary}")
        if report.root_cause is not None:
            print(f"root cause : {report.root_cause.summary}")
        print("decision path:")
        for step in report.decision_path:
            flag = "  <-- failure" if step.is_failure else ""
            print(f"  {step.index}. {step.kind.value:9} {step.name:16} [{step.status.value}]{flag}")
        print("findings:")
        for f in report.findings:
            print(f"  [{f.severity.value:8}] {f.code:16} {f.summary}")

        ar.reset()


if __name__ == "__main__":
    main()
