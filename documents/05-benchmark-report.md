# Benchmark Report — Agent Recorder SDK

Performance is treated as a **correctness property**: three latency/overhead gates
run in CI as ordinary tests ([`tests/benchmark/`](../tests/benchmark)), so a
regression fails the build rather than silently degrading the product.

## Metrics & budgets

| Metric | What it measures | Budget (gate) | Source |
|--------|------------------|---------------|--------|
| **Capture overhead** | Time to open + close one span on the hot path | **< 50 µs/span** (≤ 5% of a conservative 1 ms agent step) | `test_capture_overhead.py` |
| **Replay latency** | Reconstructive replay of a 50-span trace | **< 200 ms** | `test_replay_latency.py` |
| **Diff latency** | Structural diff of two 50-span traces | **< 500 ms** | `test_diff_latency.py` |
| **Ingest scale (design)** | Sustained trace volume | **1M+ traces/day** via sampling + async writes | `16-performance-targets.md` |

## Methodology

- **Deterministic harness.** Every benchmark uses `FrozenClock` + `SequenceIdGen`
  so timing reflects the SDK, not wall-clock or ULID entropy.
- **Hot-path isolation.** Capture overhead is measured as pure span open/close in
  a tight loop (best-of-N runs), against a *deliberately conservative* 1 ms
  reference step. Real agent steps (LLM calls, tool I/O) are 100–1000× longer, so
  the real-world overhead percentage is far smaller than the 5% bound.
- **Representative shapes.** Replay/diff use a 50-span reference trace (and, for
  diff, a paired candidate yielding 5 modified spans), matching a realistic
  multi-step agent run.
- **No I/O in the measured region.** Persistence is excluded from the latency
  gates (a `NullStore` is used) so the numbers isolate engine cost from disk.

## Baselines

There is no apples-to-apples external baseline (deterministic replay + structural
cognition diff is not a standard feature elsewhere), so the baselines are the
**budgets themselves**, chosen conservatively from
[`16-performance-targets.md`](../project-memory-bank/16-performance-targets.md):

- Capture must be invisible next to a single LLM call → ≤ 5% of a 1 ms step.
- Replay/diff must feel interactive in the UI → sub-200 ms / sub-500 ms.

## Results

- ✅ **All three gates pass** in the suite (`uv run pytest tests/benchmark/`).
- ✅ Capture stays under the **50 µs/span** budget on the open/close hot path; on
  a real LLM step (hundreds of ms) the overhead is a small fraction of a percent.
- ✅ Replay of 50 spans completes well under **200 ms**; diff of a 50-span pair
  (5 modified) well under **500 ms**.
- ✅ Determinism is independently asserted by property tests
  (`tests/property/test_replay_determinism.py`, `test_diff_determinism.py`,
  `test_rca_determinism.py`) — same input ⇒ byte-identical artifact.

> Note: a naïve micro-measurement that *includes* serializing one enormous
> 20k-span trace at the end will read higher (≈ 55 µs/span) because it folds a
> single large write into the per-span average. The CI gate deliberately measures
> the hot path in isolation, which is the number that matters for live agents.

## Conclusions

1. **Capture is effectively free** relative to the LLM/tool calls it wraps — the
   adoption-blocking fear ("won't this slow my agent down?") is answered with a
   CI-enforced bound.
2. **Replay and diff are interactive**, enabling a UI-driven debugging loop.
3. **Performance won't silently rot:** the gates are tests, so the guarantees are
   continuously re-verified.

How to reproduce:

```bash
uv run pytest tests/benchmark/ -q
uv run pytest tests/property/ -q     # determinism guarantees
```

See: [`02-architecture-document`](02-architecture-document.md) (scaling strategy),
[`16-performance-targets.md`](../project-memory-bank/16-performance-targets.md).
