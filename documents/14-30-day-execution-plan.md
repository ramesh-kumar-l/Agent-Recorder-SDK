# 30-Day Execution Plan — Agent Recorder SDK

Assumes **3 hours/day**. The code is done; this month is about **packaging,
publishing, and visibility** so the finished work actually generates signal.
Sequenced for maximum compounding: front door first, then the content engine.

> Principle: ship something public every few days. Momentum > perfection.

---

## Week 1 — Front door & first release

**Goal:** a stranger landing on the repo "gets it" in 30 seconds, and can
`pip install`.

- **Day 1–2:** README refresh per [`04`](04-open-source-readme.md) — badges, hero
  line, above-the-fold 10-line quickstart, status "Phases 1–9 · 293 tests,"
  comparison table. Record a 30-second asciinema/GIF of `seed_golden → rca → UI`.
- **Day 3:** Add `CONTRIBUTING.md`, `CHANGELOG.md`, issue/PR templates. "Active
  project" signal.
- **Day 4:** First PyPI release. Verify `pip install agent-recorder`; tag `v0.1.0`.
- **Day 5:** Polish the golden examples doc + the hosted-demo plan. Make sure
  `python scripts/seed_golden.py` is the first thing the README tells people to do.

**Deliverable:** a release-ready, screenshot-worthy repo + PyPI package.

## Week 2 — Launch the flagship

**Goal:** the anchor post is live and seeded into communities.

- **Day 6–8:** Finalize blog post 1 (flagship) from
  [`/blog_series/01`](../blog_series/01-flagship-you-cant-debug-what-you-cant-replay.md);
  tighten the demo, polish the mermaid diagram.
- **Day 9:** Publish post 1 (Medium, canonical) + cross-post Dev.to. Pin from repo
  and LinkedIn.
- **Day 10:** "Show HN" + relevant subreddits + X/LinkedIn. Be present in the
  comments all day (this is where the signal/feedback is).
- **Day 11–12:** Publish post 2 (Recording). Capture feedback from launch into a
  short follow-up / issues backlog.

**Deliverable:** flagship + post 2 live; first inbound (stars/issues/comments).

## Week 3 — Sustain the series & one integration

**Goal:** prove cadence and reduce "can I use it on *my* agent?" friction.

- **Day 13–14:** Posts 3 (Replay) and 4 (Diff) — the two most technically
  impressive; expect the best engagement.
- **Day 15–17:** Build **one** framework integration (LangGraph **or** CrewAI) +
  an example that records a real run end-to-end. This is the "point it at your
  agent" answer.
- **Day 18–19:** Posts 5 (Snapshots) and 6 (RCA). Link the new integration from
  the RCA post's CTA.

**Deliverable:** 6 posts live, 1 real integration, a sharper adoption path.

## Week 4 — Depth, talk, and the gate

**Goal:** finish the series, convert it into a talk, decide the next bet.

- **Day 20–22:** Posts 7 (zero-dep API), 8 (enterprise), 9 (performance).
- **Day 23–24:** Post 10 (multi-tenant) — closes the arc. Write a short
  "what I learned building this" retrospective tying back to the thesis.
- **Day 25–26:** Assemble the talk deck ([`09`](09-talk-deck.md)) from the posts'
  diagrams; submit to one meetup/CFP.
- **Day 27–28:** Update resume/LinkedIn with bullets from
  [`12`](12-career-leverage-analysis.md); record the 60-second pitch.
- **Day 29–30:** **Decision gate.** Review signal (stars, issues, inbound,
  waitlist). Pick the month-2 focus: deepen product, push the startup test
  ([`13`](13-startup-leverage-analysis.md)), or lean into job search with the
  portfolio. Write it down.

**Deliverable:** full 10-post series, a submitted talk, updated career assets, and
a chosen next bet.

---

## Daily rhythm (to protect the 3 hours)

- **First 30 min:** respond to issues/comments (community compounds only if you
  show up).
- **Middle 2 hours:** the day's primary deliverable.
- **Last 30 min:** one distribution action (share, cross-post, DM, CFP).

## What to measure

- Stars, unique visitors, post reads/claps, inbound issues/PRs, waitlist signups.
- The leading indicator that matters most: **someone describing a real problem
  they solved with it.**

See: [`07-blog-series-plan`](07-blog-series-plan.md),
[`00-pareto-analysis`](00-pareto-analysis.md).
