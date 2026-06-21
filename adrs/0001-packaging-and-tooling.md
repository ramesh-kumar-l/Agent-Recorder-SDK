# ADR-0001 — Packaging & Tooling

- Status: Accepted
- Date: 2026-06-21
- Phase: 1

## Context
Phase 1 needs a Python build/test toolchain. Options considered: poetry, hatch,
PDM, uv, plain setuptools. The project values <10-minute adoption, reproducible
environments, and CI speed.

## Decision
- **Build backend:** `hatchling` (PEP 517), configured in `pyproject.toml`.
- **Environment & installer:** **uv** for venv creation and dependency install
  (fast, lockable, standards-based).
- **Layout:** package lives at `sdk/agent_recorder/`; `pyproject` points the
  wheel target and `pytest`/`mypy` paths at `sdk/`.
- **Quality tools:** `ruff` (lint + import sort), `mypy --strict` (types),
  `pytest` (+ `hypothesis`, `pytest-benchmark`).
- **Runtime dependencies:** **none.** The SDK is pure stdlib. This is a
  deliberate adoption-first choice — installing Agent Recorder can never break a
  host's dependency tree.

## Consequences
- Contributors use `uv venv` + `uv pip install -e ".[dev]"`.
- Zero runtime deps keeps the capture path light and supply-chain surface
  minimal; optional integrations (OTel, vendor SDKs) will be extras, not core.
- Lock file (`uv.lock`) is git-ignored for the library; apps may pin their own.

## Alternatives rejected
- **poetry**: heavier, slower resolver, non-PEP-621 history.
- **setuptools only**: more boilerplate, weaker dev ergonomics.
