"""Pure, immutable domain model for Agent Recorder.

This package has no I/O and no third-party dependencies. Names defined here
are canonical across the codebase (see project-memory-bank/05-domain-model.md).
"""

from agent_recorder.domain.diff import (
    ChangeKind,
    DiffSummary,
    FieldDelta,
    OutcomeDelta,
    SpanDiff,
    TraceDiff,
)
from agent_recorder.domain.errors import (
    ConfigurationError,
    DiffError,
    RcaError,
    RecorderError,
    RedactionError,
    ReplayError,
    SerializationError,
    StorageError,
)
from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.rca import (
    DecisionStep,
    Finding,
    RcaReport,
    RootCause,
    Severity,
)
from agent_recorder.domain.replay import (
    ReplayMode,
    ReplayResult,
    ReplaySession,
    ReplayStep,
)
from agent_recorder.domain.schema import SCHEMA_VERSION
from agent_recorder.domain.snapshot import (
    MemoryRef,
    PolicyRef,
    PromptContext,
    PromptMessage,
    Snapshot,
    SnapshotScope,
    ToolSpec,
)
from agent_recorder.domain.span import Event, Span, SpanKind
from agent_recorder.domain.trace import Totals, Trace
from agent_recorder.domain.value_objects import (
    Cost,
    ErrorInfo,
    Redaction,
    RedactionStrategy,
    Status,
    TokenUsage,
)

__all__ = [
    "SCHEMA_VERSION",
    "TraceId",
    "SpanId",
    "Status",
    "TokenUsage",
    "Cost",
    "ErrorInfo",
    "Redaction",
    "RedactionStrategy",
    "SpanKind",
    "Event",
    "Span",
    "Trace",
    "Totals",
    "ReplayMode",
    "ReplayStep",
    "ReplayResult",
    "ReplaySession",
    "ChangeKind",
    "FieldDelta",
    "SpanDiff",
    "DiffSummary",
    "OutcomeDelta",
    "TraceDiff",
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
    "RecorderError",
    "ConfigurationError",
    "StorageError",
    "SerializationError",
    "RedactionError",
    "ReplayError",
    "DiffError",
    "RcaError",
]
