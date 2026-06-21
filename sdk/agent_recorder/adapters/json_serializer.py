"""JsonSerializer: the canonical Serializer (pretty JSON on disk)."""

from __future__ import annotations

import json

from agent_recorder.domain.errors import SerializationError
from agent_recorder.domain.trace import Trace
from agent_recorder.serialization.json_codec import (
    pretty_bytes,
    trace_from_dict,
    trace_to_dict,
)


class JsonSerializer:
    """Encodes traces as human-readable JSON and decodes them back."""

    def to_bytes(self, trace: Trace) -> bytes:
        try:
            return pretty_bytes(trace_to_dict(trace))
        except Exception as exc:
            raise SerializationError(f"failed to encode trace: {exc}") from exc

    def from_bytes(self, data: bytes) -> Trace:
        try:
            return trace_from_dict(json.loads(data.decode("utf-8")))
        except Exception as exc:
            raise SerializationError(f"failed to decode trace: {exc}") from exc
