"""ReplayCursor: stateful step-through over an immutable ReplaySession.

The session itself is immutable; the cursor holds only a position, so multiple
cursors can walk the same session independently. Position ``-1`` means "before
the first step" (the initial state). See project-memory-bank/07-replay-model.md.
"""

from __future__ import annotations

from typing import Any

from agent_recorder.domain.replay import ReplaySession, ReplayStep


class ReplayCursor:
    """Navigates the steps of a ReplaySession: next / prev / goto / state."""

    def __init__(self, session: ReplaySession) -> None:
        self._session = session
        self._pos = -1  # before the first step

    @property
    def session(self) -> ReplaySession:
        return self._session

    @property
    def position(self) -> int:
        return self._pos

    def next(self) -> ReplayStep | None:
        """Advance one step. Returns None if already at the end."""
        if self._pos + 1 >= self._session.step_count:
            return None
        self._pos += 1
        return self._session.step_at(self._pos)

    def prev(self) -> ReplayStep | None:
        """Step back one. Returns None if already before the first step."""
        if self._pos < 0:
            return None
        self._pos -= 1
        return None if self._pos < 0 else self._session.step_at(self._pos)

    def goto(self, index: int) -> ReplayStep:
        """Jump to ``index`` (0-based). Raises IndexError if out of range."""
        if not 0 <= index < self._session.step_count:
            raise IndexError(
                f"step {index} out of range [0, {self._session.step_count})"
            )
        self._pos = index
        return self._session.step_at(index)

    def state(self) -> dict[str, Any]:
        """Accumulated state at the current position."""
        return self._session.state_at(self._pos)

    def reset(self) -> None:
        """Return to the start (before the first step)."""
        self._pos = -1
