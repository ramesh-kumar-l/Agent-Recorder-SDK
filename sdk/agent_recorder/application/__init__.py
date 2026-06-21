"""Application layer: use cases that orchestrate ports.

``Recorder`` implements the RecordExecution use case (see
project-memory-bank/13-api-contracts.md). ``ActiveTrace``/``ActiveSpan`` are the
mutable capture builders that emit immutable domain objects on seal.
"""

from agent_recorder.application.builders import ActiveSpan, ActiveTrace
from agent_recorder.application.config import Config, build_recorder
from agent_recorder.application.recorder import Recorder

__all__ = ["Recorder", "ActiveTrace", "ActiveSpan", "Config", "build_recorder"]
