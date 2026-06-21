# 01 — Strategic Thesis

## The shift
Today the AI stack is shallow:
```
Question → Agent → Answer
```
Tomorrow it is deep and accountable:
```
Question → Context → Memory → Tools → Decisions → Actions → Audit Trail → Replay
```

## Long-term product thesis
The future AI stack requires five pillars:
```
Models + Memory + Trust + Observability + Replayability
```
- **Models** — commoditizing (OpenAI, Anthropic, Gemini, OSS).
- **Memory** — owned by SCP Memory Engine.
- **Trust** — owned by SCP Trust Engine.
- **Observability + Replayability** — **owned by Agent Recorder.**

## Why now
1. Agents are moving to production; failures are non-deterministic and unexplainable.
2. Regulators (EU AI Act, SOC2, sector rules) demand auditable AI decisions.
3. Debugging an agent today = re-running and hoping. There is no flight recorder.
4. OpenTelemetry won observability for services; nothing equivalent exists for *cognition*.

## The wedge
Start where pain is sharpest and adoption is frictionless: **execution recording for a single agent** (Phase 1). Expand into replay → diff → RCA → visualization → enterprise.

## Defensibility
- **Data gravity**: once traces accumulate, they become the system of record for "why".
- **Ecosystem lock-in via openness**: OSS-first, integrates with everything, owned by no single model vendor.
- **SCP synergy**: deep integration with Memory/Trust/Query engines that competitors lack.

## Non-goals
- Not an agent framework. Not a model router. Not a memory store. Not a prompt manager.
- We instrument and explain; we do not decide for the agent.

See also: [[00-project-vision]], [[18-go-to-market]], [[17-open-source-strategy]].
