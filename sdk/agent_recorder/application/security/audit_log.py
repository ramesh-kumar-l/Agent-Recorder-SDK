"""AuditLogger: mint and persist audit events (Phase 7).

Wraps an ``AuditSink`` with the clock and id generator. Auditing must never
crash a request, so a sink failure is logged and swallowed (consistent with the
SDK's never-crash-the-host contract). See project-memory-bank/10-security-model.md.
"""

from __future__ import annotations

import logging
from typing import Any

from agent_recorder.domain.audit import AuditEvent
from agent_recorder.ports.audit_sink import AuditSink
from agent_recorder.ports.clock import Clock
from agent_recorder.ports.id_gen import IdGen

_log = logging.getLogger("agent_recorder.audit")


class AuditLogger:
    """Records audited actions through an ``AuditSink``."""

    def __init__(
        self, sink: AuditSink, clock: Clock, id_gen: IdGen, *, enabled: bool = True
    ) -> None:
        self._sink = sink
        self._clock = clock
        self._id_gen = id_gen
        self._enabled = enabled

    def record(
        self,
        *,
        principal_id: str,
        action: str,
        resource: str,
        outcome: str,
        **detail: Any,
    ) -> None:
        if not self._enabled:
            return
        event = AuditEvent(
            event_id=str(self._id_gen.new_trace_id()),
            occurred_at=self._clock.now_ns(),
            principal_id=principal_id,
            action=action,
            resource=resource,
            outcome=outcome,
            detail=dict(detail),
        )
        try:
            self._sink.record(event)
        except Exception:  # auditing must not break the request path
            _log.warning("failed to record audit event %s", action, exc_info=True)

    def read(self, limit: int | None = None) -> list[AuditEvent]:
        return self._sink.read(limit)
