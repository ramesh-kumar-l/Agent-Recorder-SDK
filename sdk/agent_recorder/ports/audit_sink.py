"""Audit sink port (Phase 7).

An ``AuditSink`` appends immutable ``AuditEvent`` records and can read them
back (newest first) for compliance export. The default adapter is append-only
JSONL on the local filesystem. See project-memory-bank/10-security-model.md.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from agent_recorder.domain.audit import AuditEvent


@runtime_checkable
class AuditSink(Protocol):
    """Append-only persistence for audit events."""

    def record(self, event: AuditEvent) -> None: ...

    def read(self, limit: int | None = None) -> list[AuditEvent]:
        """Return events newest-first, optionally capped at ``limit``."""
        ...
