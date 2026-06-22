"""Audit events (Phase 7): an immutable record of who did what, when, to what.

Every privileged operation at the API boundary emits one ``AuditEvent``. They
are append-only and form the substance of a compliance export.
See project-memory-bank/10-security-model.md and adrs/0010-data-governance.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class AuditEvent:
    """One audited action. ``outcome`` is allow/deny/ok/error."""

    event_id: str
    occurred_at: int  # nanoseconds since the epoch
    principal_id: str
    action: str  # e.g. "trace.read", "trace.erase", "retention.sweep"
    resource: str  # resource id, or "*" for collection-wide actions
    outcome: str
    detail: dict[str, Any] = field(default_factory=dict)
