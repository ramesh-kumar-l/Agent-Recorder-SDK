"""Reconstructive state accumulation.

Walks the ordered spans and folds them into a running replay state. Each span
produces one ``ReplayStep`` carrying snapshots of the state before and after the
span is applied — the deterministic "state restoration" of replay.

State is intentionally compact: it references spans by id/name and accumulates
token usage, tool results, retrievals, decisions and errors seen so far. It
never inlines large payloads, so a session stays small and byte-stable.
See project-memory-bank/07-replay-model.md.
"""

from __future__ import annotations

import copy
from typing import Any

from agent_recorder.domain.replay import ReplayStep
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.value_objects import Status, TokenUsage


def initial_state() -> dict[str, Any]:
    """The replay state before any span is applied."""
    return {
        "steps_applied": 0,
        "tokens": {"prompt": 0, "completion": 0, "total": 0},
        "tools": [],
        "retrievals": [],
        "decisions": [],
        "errors": [],
    }


def build_steps(ordered: list[Span]) -> tuple[ReplayStep, ...]:
    """Fold ordered spans into replay steps with bracketing state snapshots."""
    state = initial_state()
    steps: list[ReplayStep] = []
    for index, span in enumerate(ordered):
        before = copy.deepcopy(state)
        _apply(state, span)
        steps.append(
            ReplayStep(
                index=index,
                span_id=span.span_id,
                kind=span.kind,
                name=span.name,
                status=span.status,
                state_before=before,
                state_after=copy.deepcopy(state),
            )
        )
    return tuple(steps)


def _apply(state: dict[str, Any], span: Span) -> None:
    """Mutate ``state`` to fold in one span (deterministic)."""
    state["steps_applied"] += 1
    ref = {"span_id": str(span.span_id), "name": span.name}

    if span.kind is SpanKind.LLM:
        _add_tokens(state["tokens"], span.attributes.get("token_usage"))
    elif span.kind is SpanKind.TOOL:
        state["tools"].append({**ref, "status": span.status.value})
    elif span.kind is SpanKind.RETRIEVAL:
        state["retrievals"].append(ref)
    elif span.kind is SpanKind.DECISION:
        state["decisions"].append({**ref, "status": span.status.value})

    if span.status is Status.ERROR or span.error is not None:
        state["errors"].append(
            {
                "span_id": str(span.span_id),
                "type": span.error.type if span.error else "error",
                "message": span.error.message if span.error else "",
            }
        )


def _add_tokens(running: dict[str, Any], raw: Any) -> None:
    if not isinstance(raw, dict):
        return
    delta = TokenUsage(
        prompt=int(raw.get("prompt", 0)),
        completion=int(raw.get("completion", 0)),
        total=int(raw.get("total", 0)),
    )
    running["prompt"] += delta.prompt
    running["completion"] += delta.completion
    running["total"] += delta.total
