# ADR-0006 — Context Snapshot Engine

- Status: Accepted
- Date: 2026-06-21
- Phase: 4

## Context
Phase 4 captures the agent's **context state** — *what the agent saw* — so that
replay, diff and (later) RCA can reason about the inputs to a decision, not just
its trace. The exit criteria (project-memory-bank/implementation-status.md)
require a `Snapshot` carrying prompt / memory-ref / policy / tool-registry / env,
a `SnapshotStore`, and a `snapshot(scope)` API. Two hard constraints apply:
SCP owns knowledge/trust/retrieval/governance, so we may store **references**
to memories and policies but never their content
(project-memory-bank/11-trust-boundaries.md); and PII must be redacted **before**
persistence (project-memory-bank/10-security-model.md), since prompts and env are
among the most sensitive data in the stack.

## Decision
- **`Snapshot` is an immutable domain artifact** (frozen dataclass, like
  `Trace`/`ReplaySession`/`TraceDiff`): `snapshot_id`, `scope` (a label for the
  context being captured), `created_at`, an optional linked `trace_id`, and the
  five context dimensions — `prompt: PromptContext | None`,
  `memory_refs: tuple[MemoryRef, ...]`, `policy: PolicyRef | None`,
  `tools: tuple[ToolSpec, ...]`, `env: dict` — plus an audited `redactions`
  tuple. `populated_scopes` reports which dimensions actually carry data.
- **Memory and policy are references only.** `MemoryRef`/`PolicyRef` hold just
  `id + version`. The Recorder never stores SCP-owned content; resolving a ref to
  a description is the `ScpMemoryPort`'s job, on demand, read-only.
- **Redaction before persistence, reusing the Recorder's pattern.** The engine
  builds the snapshot, serializes to its wire dict, runs the same configured
  `Redactor`, re-attaches the audit `redactions`, and rebuilds the domain object
  from the redacted dict — so the returned object is exactly what was stored.
  PII in prompt messages and sensitive `env` keys (e.g. `api_key`) never reach
  disk.
- **`SnapshotStore` is a new driven port** with a `LocalSnapshotStore` adapter
  mirroring `LocalJSONStore`: one atomic JSON file per snapshot under
  `<root>/snapshots/<snapshot_id>.json`, ULID filenames so a reversed listing is
  newest-first. Snapshot ids reuse `TraceId` (a ULID), as diff/replay ids do.
- **Determinism via injected ports.** `SnapshotEngine` takes
  `Clock` + `IdGen` + `Redactor` + `SnapshotStore` — the same composition pattern
  as the other engines. With `FrozenClock`/`SequenceIdGen` the same context
  yields a **byte-identical** snapshot (property-tested).
- **`snapshot(scope, ...)` is an explicit capture op.** The caller passes context
  it has already assembled; the facade wires a lazily-built global engine, and
  `agent-recorder snapshots` / `agent-recorder snapshot <id>` expose read access.

## Rationale
- Mirroring the existing engine/codec/adapter/composition-root structure keeps a
  single mental model across the SDK and reuses the proven redact-the-wire-dict
  flow, so the feature is small and obvious (simplicity-first).
- Reference-only memory/policy is the trust boundary made concrete: the snapshot
  is additive to SCP and can never leak or duplicate SCP state.

## Consequences / tradeoffs
- **Capture surfaces typed errors rather than degrading.** Unlike the record hot
  path (which swallows failures so it never crashes the host), `snapshot()` is
  invoked explicitly with assembled context and is not auto-instrumented onto the
  per-step path, so a `StorageError` propagates. If snapshotting later moves onto
  an auto-instrumented hot path, it should adopt the fail-safe degradation
  pattern; called out here so the decision is deliberate, not accidental.
- **No latency benchmark.** The exit criteria set no snapshot latency gate and
  capture is off the per-step path, so no benchmark is added (avoids speculative
  work); the determinism + round-trip harness is the guarantee that matters.
- **Prompt content is stored literally (after redaction).** Semantic/embedding
  views of prompts are an SCP Query-port concern, deferred — never reimplemented
  here.

## Alternatives rejected
- **Store resolved SCP memory/policy content in the snapshot**: rejected —
  violates the trust boundary and duplicates SCP state; we store refs and resolve
  on demand.
- **Reuse `TraceStore` for snapshots**: rejected — different aggregate and wire
  shape; a dedicated `SnapshotStore` keeps each store cohesive and lets backends
  evolve independently.
- **Add a `snapshot` capture command to the CLI**: rejected — context originates
  inside a running agent, not the shell; the CLI exposes read access
  (`snapshots`, `snapshot <id>`) only.
