# Principal-Engineer Case Study — Agent Recorder SDK

> A narrative for interviews, promo packets, and tech-leadership conversations.
> Framed for Staff/Principal: system-design depth, explicit trade-offs, and
> ownership across the full lifecycle. First person, factual, no inflation.

---

## Problem

AI agents were moving from single prompt→response calls to long-lived, multi-step
systems (retrieve → decide → call tools → remember). The debugging tooling didn't
follow. Failures were **non-deterministic** (re-running rarely reproduced them),
cognition was **opaque** (logs showed HTTP spans, not the decision path), there was
**no regression signal** when a prompt or model changed, and the most sensitive
data in the stack (raw prompts, tool args) was exactly what teams were tempted to
log in the clear.

The thesis: *you can't debug what you can't replay.* So build the replay.

## Constraints

I set hard constraints up front and held them across all nine phases:

- **Zero runtime dependencies.** Installing the SDK must never alter a host
  agent's dependency tree. Pure stdlib core; heavy features are optional,
  lazy-imported extras.
- **Fail-safe capture.** The recorder must never crash or alter the host's control
  flow — exceptions propagate unchanged.
- **Determinism is provable**, not aspirational.
- **Additive only.** No breaking changes between phases; never reimplement the
  Semantic Control Plane (memory/trust/governance) — integrate by reference.
- **Discipline:** every file < 300 lines, every side effect behind a port, every
  significant decision an ADR, every feature tested.

## Architecture

Hexagonal (ports & adapters) with an immutable domain core:

- **Domain:** frozen-dataclass `Trace`/`Span` + analysis artifacts
  (`ReplaySession`, `TraceDiff`, `RcaReport`, `Snapshot`); zero I/O.
- **Ports:** `Clock`, `IdGen`, `TraceStore`, `Serializer`, `Exporter`,
  `Redactor`, and read-only SCP ports.
- **Adapters:** `LocalJSONStore` (default), SQLite/Postgres, S3, OTLP/JSON
  exporter, Fernet encryption — each swappable, optionals lazy-imported.
- **Determinism harness:** the *same* engines run with `SystemClock`/`UlidIdGen`
  in production and `FrozenClock`/`SequenceIdGen` in tests — one mental model,
  byte-stable golden artifacts.

The defining move: **all non-determinism is a port.** That single decision is what
makes replay provable, diff stable, and RCA repeatable.

## Key trade-offs (and the calls I made)

| Tension | Call | Why it was right |
|---------|------|------------------|
| Ergonomics vs. zero deps | Hand-rolled serialization/HTTP/OTLP over pydantic/FastAPI/otel-sdk | Adoption friction kills SDKs; the maintenance cost bought frictionless install. |
| Fidelity vs. safety in replay | Reconstructive-only, defer live replay | Provable determinism with no risk of firing real tools. |
| Power vs. determinism in diff | Structural alignment over semantic/LLM diff | Deterministic, cheap, explainable; semantic judgment is SCP's job. |
| Completeness vs. boundary in snapshots | Memory/policy as references | Honors the trust boundary; avoids data duplication and leakage. |
| Scale vs. simplicity | Ship `LocalJSONStore` first, add buffering/pooling/SQL later | 10-minute first run now; scale path proven in Phases 7–9. |

## Impact

- **Nine phases shipped**, 293 tests green, ruff + `mypy --strict` clean, 115
  source files — record → replay → diff → snapshot → RCA → visualization →
  enterprise → performance → multi-tenant SaaS.
- **A new debugging loop:** replay the exact run, diff against a good one, get a
  defensible root cause — instead of "run it again and watch."
- **Production-ready operations:** RBAC, encryption-at-rest, retention/erasure,
  audit, multi-tenant isolation, rate limiting, Prometheus `/metrics`, Helm/k8s.
- **Performance guaranteed by CI gates** (capture < 50 µs/span; replay < 200 ms;
  diff < 500 ms) so the guarantees can't silently regress.
- **Ecosystem fit:** W3C TraceContext + OTLP export bridge agent cognition into
  the OpenTelemetry tools teams already run.

## Lessons learned

1. **Constraints are a design tool.** "Zero dependencies" forced cleaner
   boundaries than I'd have drawn under convenience.
2. **Make the hard property structural.** Determinism wasn't bolted on as a test
   mode; isolating it behind two ports made every downstream feature simpler.
3. **Trust boundaries must be enforced in the type system, not the docs.** Storing
   references (not content) for SCP-owned data kept the boundary honest as the
   surface grew.
4. **Ship the cheap default first.** `LocalJSONStore` got users to value in
   minutes; the scale story could follow once the shape was right.
5. **ADRs are leverage.** Ten decision records turned a solo project into a
   legible, defensible system others (and interviewers) can reason about.

See: [`01-engineering-thesis`](01-engineering-thesis.md),
[`12-career-leverage-analysis`](12-career-leverage-analysis.md).
