# Reusable Asset Catalog — Agent Recorder SDK

Patterns, templates, and harnesses extracted from this project that transfer to
*other* systems. These are the compounding assets — each one is reusable IP you
can apply at your next job or in your next project.

---

## 1. Architectural patterns

### Ports-for-non-determinism
Isolate *all* non-determinism (time, ids, randomness) behind narrow ports
(`Clock`, `IdGen`). Inject real implementations in prod, seeded ones in tests.
**Payoff:** provable determinism, trivial golden tests, replayability.
→ `ports/clock.py`, `ports/id_gen.py`, `testing.py`.

### Composition root per use case
Each engine (`Recorder`, `ReplayEngine`, …) is wired by a single `build_*`
factory from a `Config`. No service locator, no globals in the core.
**Payoff:** explicit dependency graph; swap any adapter in one place.
→ `application/config.py` `build_recorder/...`.

### Reference-only trust boundary
For data owned by another system, store **typed references** (`MemoryRef`,
`PolicyRef`), never the content. Enforce it in the domain types.
**Payoff:** no duplication, no leakage, an honest boundary that survives growth.

### Decorator adapters
Add behavior by wrapping a port, not by editing implementations:
`EncryptingSerializer` wraps any `Serializer`; `BufferedTraceStore` wraps any
`TraceStore`. **Payoff:** orthogonal features compose without backend changes.

### Sentinel-key transport switch
Return `{"_prometheus_text": ...}` from a handler so the writer switches content
type without a parallel routing system. **Payoff:** one code path, format chosen
by data. → `server/metrics_handler.py` + `server/app.py`.

## 2. Design patterns

- **Codec-per-artifact:** every domain object has a `*_codec` with `encode`/
  `decode` and a round-trip test. Keeps serialization out of the domain.
- **Immutable + `__post_init__` validation:** frozen dataclasses that validate on
  construction → illegal states are unrepresentable.
- **Fail-safe context managers:** `__exit__` records the error and returns
  `False` — observe without altering host control flow.

## 3. Testing & evaluation frameworks

### Determinism harness
`FrozenClock` + `SequenceIdGen` → byte-stable artifacts. Pair with property tests
(`hypothesis`) asserting *same input ⇒ identical output*.
→ `tests/property/test_*_determinism.py`.

### Golden regression harness
Generate a baseline artifact, commit it, diff future runs against it; a
structural diff (not text diff) makes the comparison robust.
→ `tests/golden/`.

### Performance-as-a-test gates
Encode latency/overhead budgets as ordinary asserting tests so regressions fail
CI. Template:
```python
PER_SPAN_BUDGET = REFERENCE_STEP * OVERHEAD_BUDGET   # e.g. 1ms * 5% = 50µs
assert measured < PER_SPAN_BUDGET, f"{measured*1e6:.1f}µs > budget"
```
→ `tests/benchmark/`.

## 4. SDK patterns

- **10-minute adoption surface:** a process-global built lazily from `Config`, so
  `with ar.record(...)` works with zero setup; `configure(**kwargs)` validates
  against `Config` fields.
- **Optional, lazy-imported extras:** heavy deps (crypto/Postgres/S3) import only
  when used and raise a typed `DependencyError`, never `ImportError`. Core stays
  zero-dep.

## 5. Documentation templates

### ADR template (distilled from 10 ADRs)
```markdown
# ADR-NNNN — <Title>
Status: Accepted · Date: <date> · Phase: <n>
## Context        # forces, constraints
## Decision       # what we will do
## Rationale      # why this over the alternatives
## Consequences   # tradeoffs, what becomes harder
## Alternatives rejected
```

### Project memory-bank template
Numbered, append-only knowledge base (`00-vision` → domain models → ops) +
a compressed `active-context.md` "save state" read first on resume +
`implementation-status.md` per-phase exit criteria. Enables multi-session work
to survive context loss.

### Phase roadmap template
Strict phases, each with a one-line goal, explicit **exit criteria**, and a
quality gate (tests + ruff + `mypy --strict`). "Done" is defined before work
starts.

---

**How to reuse:** these are deliberately project-agnostic. The determinism
harness, performance gates, ADR/memory-bank templates, and ports-for-non-
determinism pattern apply to almost any system that needs reproducibility.

See: [`02-architecture-document`](02-architecture-document.md),
[`03-adr-collection`](03-adr-collection.md).
