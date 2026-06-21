"""Pure, immutable domain model for Agent Recorder.

This package has no I/O and no third-party dependencies. Names defined here
are canonical across the codebase (see project-memory-bank/05-domain-model.md).
"""

from agent_recorder.domain.errors import (
    ConfigurationError,
    RecorderError,
    RedactionError,
    SerializationError,
    StorageError,
)
from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.schema import SCHEMA_VERSION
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
    "RecorderError",
    "ConfigurationError",
    "StorageError",
    "SerializationError",
    "RedactionError",
]
