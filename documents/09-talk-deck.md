# Talk / Presentation Deck — Agent Recorder SDK

## Talk title

**"You Can't Debug What You Can't Replay: Building a Flight Recorder for AI Agents"**

Alt titles: *"OpenTelemetry for AI Cognition"* · *"Deterministic Replay for
Non-Deterministic Agents."*

## Audience

- **Primary:** ML/platform engineers shipping LLM agents to production.
- **Secondary:** observability/SRE folks, eng leaders evaluating AI tooling.
- **Venues:** local AI/Python meetups → PyData / regional confs → (stretch)
  KubeCon observability track or an OTel GenAI session.
- **Length:** 25–30 min + Q&A (slides scale down to a 10-min lightning version).

## Through-line

One promise, demonstrated live: *record → replay → diff → explain.* Every slide
serves that arc; the demo is the climax.

## Slide-by-slide outline (~22 slides)

1. **Title** — name, tagline, repo URL/QR.
2. **The pager goes off** — an agent did something wrong in prod. Now what?
3. **"Run it again"** — why re-running fails (non-determinism). Audience nods.
4. **What logs show vs. what you need** — HTTP spans vs. the decision path.
5. **Thesis** — you can't debug what you can't replay.
6. **What "replay" must mean** — same input ⇒ identical run. Provable.
7. **The one idea** — *make all non-determinism a port* (`Clock`, `IdGen`).
8. **Architecture** — the hexagonal diagram (one slide, builds in 3 clicks).
9. **The domain** — immutable `Trace`/`Span`; fail-safe capture.
10. **DEMO 1 — record** — `seed_golden.py`, `agent-recorder list`.
11. **DEMO 2 — replay** — step through `long_pipeline`.
12. **Diff: the hard part** — why ID alignment fails for agents.
13. **Structural alignment** — `(parent_path, kind, name, ordinal)` + hash moves.
14. **DEMO 3 — diff** — `clean` vs `improved`: token/cost delta on screen.
15. **Explaining failure** — replay-assisted RCA, earliest-failing span,
    conservative findings (no hallucinated causes).
16. **DEMO 4 — rca** — `failing_tool` root cause + decision path.
17. **The trust boundary** — references not content; never rebuild SCP.
18. **Zero dependencies** — why, and what it cost (own your serialization/OTLP).
19. **Production ops** — RBAC, encryption, multi-tenant, `/metrics`, Helm/k8s.
20. **Performance as a test** — the three CI gates.
21. **Roadmap + the ask** — live replay, semantic diff, managed cloud; ⭐ the repo.
22. **Thanks / links** — repo, blog series, contact.

## Key slides (the five that carry the talk)

- **Slide 7 — "make non-determinism a port."** The intellectual core; the line
  people will quote.
- **Slide 8 — the hexagonal diagram.** Reuse the mermaid from
  [`02-architecture-document`](02-architecture-document.md).
- **Slide 13 — structural alignment.** A 2-trace picture showing why ids can't be
  the key but `(parent_path, kind, name, ordinal)` can.
- **Slide 14 — live diff output.** The token/cost delta is the visceral "oh, I
  want this" moment.
- **Slide 16 — live RCA.** The decision path with one flagged root cause.

## Speaker notes / delivery

- **Lead with the demo energy by slide 10**; don't spend 9 slides on theory.
- Keep terminals pre-seeded; never type ULIDs live — use the manifest.
- Have a recorded fallback of each demo in case the live env misbehaves.
- End every demo by tying back to the promise: "record → replay → diff → explain."

## Reuse

Each blog post's mermaid diagram → one slide. The case study
([`06`](06-principal-engineer-case-study.md)) → the trade-offs slides. The thesis
([`01`](01-engineering-thesis.md)) → slides 2–6.
