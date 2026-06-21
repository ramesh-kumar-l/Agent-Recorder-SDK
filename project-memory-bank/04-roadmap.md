# 04 — Roadmap

Phased, strict, no skipping, no early starts, STOP for approval after each phase.

## Phase 1 — Execution Recording
Capture complete execution traces: user input, prompt, context refs, memory refs, tool calls, tool outputs, decisions, responses, metadata.
**Deliverables**: trace domain model, Recorder SDK, local storage, JSON export, serialization layer, unit + integration tests. See [[06-trace-model]].

## Phase 2 — Replay Engine
Deterministic replay: trace replay, timeline reconstruction, step-by-step playback, state restoration.
**Deliverables**: replay runtime, replay APIs, replay storage, replay tests. See [[07-replay-model]].

## Phase 3 — Diff Engine
Execution drift: trace comparison, replay comparison, prompt/context/tool-output deltas.
**Deliverables**: diff engine, diff APIs, regression framework. See [[08-diff-model]].

## Phase 4 — Context Snapshot Engine
Capture prompt / memory / policy / tool-registry / environment snapshots.
**Deliverables**: snapshot service, serializers, persistence.

## Phase 5 — Root Cause Analysis
Failure analysis, decision-path explanation, anomaly detection, replay-assisted debugging.
**Deliverables**: RCA engine, RCA reports, RCA APIs.

## Phase 6 — Visualization Platform
Premium, enterprise-grade, dark-first TS/React UI via /frontend-design. Screens: Trace Explorer, Timeline Viewer, Replay Viewer, Context Inspector, Decision Graph, Diff Viewer, RCA Dashboard, Settings & Retention. See [[14-ui-design-system]].

## Phase 7 — Enterprise Capabilities
RBAC, multi-user, teams, retention policies, compliance exports, audit controls, governance.

## Per-phase quality gate (all required)
Unit + integration + replay + regression + performance tests, docs, architecture review, ADR updates, memory-bank updates, example app / golden demo. See [[15-testing-strategy]].

## Stop condition (every phase end)
Produce: Implementation Summary, Architecture Summary, Test Results, Risks, Technical Debt, Recommended Next Phase. Then STOP and wait for approval.
