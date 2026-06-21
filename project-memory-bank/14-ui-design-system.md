# 14 — UI Design System (Phase 6)

Built with **/frontend-design**. TypeScript + React. No toy dashboards; world-class only.

## Design ethos
Premium · enterprise-grade · dark-first · fast · minimal · developer-focused · trustworthy.
**Visual inspiration**: Linear, Datadog, GitHub, Vercel, Grafana.

## Principles
- Dark-first with a light theme parity.
- Information density without clutter (Datadog/Grafana for data; Linear for interaction polish).
- Sub-100ms interactions; virtualized lists for 1M+ traces.
- Keyboard-first navigation (Linear-style command palette).
- Trust signals everywhere: redaction badges, provenance, version stamps.

## Required screens
1. **Trace Explorer** — searchable/filterable trace list, status, cost, latency.
2. **Timeline Viewer** — waterfall of spans (Datadog APM style) with durations.
3. **Replay Viewer** — step-through playback with state inspector. See [[07-replay-model]].
4. **Context Inspector** — prompt/memory/policy/tool snapshots. See Phase 4.
5. **Decision Graph** — node graph of decisions, alternatives, branches.
6. **Diff Viewer** — side-by-side trace diff (GitHub PR style). See [[08-diff-model]].
7. **RCA Dashboard** — failure localization + explanation. See Phase 5.
8. **Settings & Retention** — RBAC, retention policies, exports. See Phase 7.

## Foundations
- Tokens: spacing, color (semantic: ok/warn/error/info), typography (mono for ids/code).
- Components: data table (virtualized), waterfall, JSON/diff viewer, graph canvas, command palette, badge, code block.
- Charts: latency/cost/token trends.

## Tech direction (decided at Phase 6 kickoff via ADR)
React + TS, a virtualization lib, a graph lib, design tokens. Backed by the HTTP API in [[13-api-contracts]].

See also: [[04-roadmap]], [[18-go-to-market]].
