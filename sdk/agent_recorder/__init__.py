"""Agent Recorder SDK — OpenTelemetry for AI Cognition.

Record, replay, diff and explain why AI agents do what they do. This is the
observability/replayability layer for agents; it integrates with (never
reimplements) the Semantic Control Plane. See project-memory-bank/.

Quickstart::

    import agent_recorder as ar

    with ar.record("support-agent.run", input={"q": "hello"}) as trace:
        with trace.span("llm", name="openai.chat") as span:
            span.set(provider="openai", model="gpt-4o")
            ...
        trace.set_output(answer="hi!")
"""

from __future__ import annotations

from agent_recorder.api import (
    configure,
    diff,
    export,
    get_diff_engine,
    get_rca_engine,
    get_recorder,
    get_replay_engine,
    get_snapshot,
    get_snapshot_engine,
    get_trace,
    instrument,
    list_snapshots,
    list_traces,
    rca,
    record,
    record_fn,
    replay,
    replay_cursor,
    reset,
    snapshot,
)
from agent_recorder.domain.diff import ChangeKind, SpanDiff, TraceDiff
from agent_recorder.domain.rca import (
    DecisionStep,
    Finding,
    RcaReport,
    RootCause,
    Severity,
)
from agent_recorder.domain.replay import ReplayMode, ReplaySession, ReplayStep
from agent_recorder.domain.snapshot import (
    MemoryRef,
    PolicyRef,
    PromptContext,
    PromptMessage,
    Snapshot,
    SnapshotScope,
    ToolSpec,
)
from agent_recorder.domain.span import SpanKind
from agent_recorder.domain.trace import Trace
from agent_recorder.domain.value_objects import Status

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "configure",
    "record",
    "record_fn",
    "instrument",
    "get_trace",
    "list_traces",
    "export",
    "replay",
    "replay_cursor",
    "diff",
    "rca",
    "snapshot",
    "get_snapshot",
    "list_snapshots",
    "get_recorder",
    "get_replay_engine",
    "get_diff_engine",
    "get_snapshot_engine",
    "get_rca_engine",
    "reset",
    "Trace",
    "SpanKind",
    "Status",
    "ReplayMode",
    "ReplaySession",
    "ReplayStep",
    "TraceDiff",
    "SpanDiff",
    "ChangeKind",
    "RcaReport",
    "RootCause",
    "DecisionStep",
    "Finding",
    "Severity",
    "Snapshot",
    "SnapshotScope",
    "PromptContext",
    "PromptMessage",
    "MemoryRef",
    "PolicyRef",
    "ToolSpec",
]
