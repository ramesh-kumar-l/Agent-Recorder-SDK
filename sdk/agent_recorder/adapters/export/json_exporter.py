"""JsonExporter: render a trace as pretty JSON bytes.

The Phase 1 exporter. An OTel exporter (Phase 1+/2) will implement the same
``Exporter`` port. See project-memory-bank/12-observability-model.md.
"""

from __future__ import annotations

from agent_recorder.domain.trace import Trace
from agent_recorder.serialization.json_codec import pretty_bytes, trace_to_dict


class JsonExporter:
    """Exports traces to canonical JSON."""

    @property
    def name(self) -> str:
        return "json"

    def export(self, trace: Trace) -> bytes:
        return pretty_bytes(trace_to_dict(trace))
