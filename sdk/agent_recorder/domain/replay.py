"""The ReplaySession aggregate: a deterministic playback of a recorded Trace.

A ReplaySession is a pure, immutable artifact derived from an immutable Trace.
Reconstructive replay re-derives the execution timeline from stored spans with
no external calls, so replaying the same trace with the same injected ports
yields a byte-identical session. See project-memory-bank/07-replay-model.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import SpanKind
from agent_recorder.domain.value_objects import Status


class ReplayMode(str, Enum):
    """How a trace is replayed.

    ``RECONSTRUCTIVE`` re-derives the timeline from stored spans offline and is
    fully deterministic. ``LIVE`` re-runs the agent against captured inputs with
    recorded responses substituted for non-deterministic calls; it requires the
    original agent code and is not available yet (see the ReplayEngine).
    """

    RECONSTRUCTIVE = "reconstructive"
    LIVE = "live"


@dataclass(frozen=True, slots=True)
class ReplayStep:
    """One step of a replay: the application of a single span to the state.

    ``state_before`` and ``state_after`` are snapshots of the accumulated replay
    state (tokens, tool results, decisions, errors seen so far) bracketing this
    span. Snapshots reference spans by id/name rather than inlining payloads.
    """

    index: int
    span_id: SpanId
    kind: SpanKind
    name: str
    status: Status
    state_before: dict[str, Any] = field(default_factory=dict)
    state_after: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class ReplayResult:
    """The terminal outcome reconstructed from the source trace."""

    status: Status
    output: dict[str, Any] = field(default_factory=dict)
    total_steps: int = 0


@dataclass(frozen=True, slots=True)
class ReplaySession:
    """An immutable, deterministic playback of one recorded trace."""

    replay_id: TraceId
    source_trace_id: TraceId
    mode: ReplayMode
    created_at: int  # epoch nanoseconds, UTC
    initial_state: dict[str, Any] = field(default_factory=dict)
    steps: tuple[ReplayStep, ...] = ()
    result: ReplayResult = field(
        default_factory=lambda: ReplayResult(status=Status.OK)
    )

    @property
    def step_count(self) -> int:
        return len(self.steps)

    def step_at(self, index: int) -> ReplayStep:
        """Return the step at ``index`` (raises IndexError if out of range)."""
        return self.steps[index]

    def state_at(self, index: int) -> dict[str, Any]:
        """Accumulated state after ``index`` steps.

        ``index == -1`` (or below) returns the initial state, before any span is
        applied. Otherwise returns ``state_after`` of the step at ``index``.
        """
        if index < 0:
            return self.initial_state
        return self.steps[index].state_after
