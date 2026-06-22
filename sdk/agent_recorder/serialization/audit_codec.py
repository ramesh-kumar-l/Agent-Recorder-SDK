"""Audit event wire codec (Phase 7): exact round-trip to/from a JSON dict."""

from __future__ import annotations

from typing import Any

from agent_recorder.domain.audit import AuditEvent


def audit_to_dict(event: AuditEvent) -> dict[str, Any]:
    return {
        "event_id": event.event_id,
        "occurred_at": event.occurred_at,
        "principal_id": event.principal_id,
        "action": event.action,
        "resource": event.resource,
        "outcome": event.outcome,
        "detail": event.detail,
    }


def audit_from_dict(data: dict[str, Any]) -> AuditEvent:
    return AuditEvent(
        event_id=data["event_id"],
        occurred_at=int(data["occurred_at"]),
        principal_id=data["principal_id"],
        action=data["action"],
        resource=data["resource"],
        outcome=data["outcome"],
        detail=dict(data.get("detail") or {}),
    )
