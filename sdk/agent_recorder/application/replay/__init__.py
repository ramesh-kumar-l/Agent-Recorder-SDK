"""Replay use cases: deterministic reconstruction and step-through of traces.

``ReplayEngine`` turns a stored ``Trace`` into an immutable ``ReplaySession``;
``ReplayCursor`` walks that session step by step. Pure and offline for the
reconstructive mode. See project-memory-bank/07-replay-model.md.
"""

from agent_recorder.application.replay.cursor import ReplayCursor
from agent_recorder.application.replay.engine import ReplayEngine

__all__ = ["ReplayEngine", "ReplayCursor"]
