# 17 — Open Source Strategy

## Mandate
Developer adoption first. Build in the open. Owned by no model vendor.

## Priorities (in order)
1. Simplicity (<10-min adoption)
2. Documentation
3. Examples
4. Reliability
5. Community

## Per-phase OSS deliverables (required)
- Example application(s) for the phase.
- A "golden demo" that shows the value in <2 minutes.
- README improvements + screenshots.
- Architecture diagrams.

## Repository hygiene
- Clean structure: `project-memory-bank/ architecture/ adrs/ benchmarks/ docs/ examples/ frontend/ sdk/ tests/`. See [[03-current-state]].
- Every public API documented. Every significant decision = an ADR in `adrs/`.
- Conventional commits, semantic versioning, no breaking changes (additive only).
- CI green + releasable after every phase.

## Licensing
- Permissive OSS core (LICENSE present). Enterprise features (Phase 7) may follow an open-core model — decided via ADR before Phase 7.

## Community surfaces (built over time)
- Quickstart, recipes per integration (openai/anthropic/langgraph/crewai/llamaindex).
- CONTRIBUTING, issue/PR templates, code of conduct, good-first-issues.
- Public roadmap mirrors [[04-roadmap]].

## Positioning
"OpenTelemetry for AI Cognition" — the open standard for recording why agents do what they do.

See also: [[18-go-to-market]], [[00-project-vision]].
