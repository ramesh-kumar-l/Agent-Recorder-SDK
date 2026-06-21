"""Exporter port: emit a trace to an external sink/format.

Exporters are egress, not storage. Phase 1 ships a JSON exporter; an OTel
exporter follows. See project-memory-bank/12-observability-model.md.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from agent_recorder.domain.trace import Trace


@runtime_checkable
class Exporter(Protocol):
    """Renders a trace into an external representation."""

    @property
    def name(self) -> str: ...

    def export(self, trace: Trace) -> bytes: ...
