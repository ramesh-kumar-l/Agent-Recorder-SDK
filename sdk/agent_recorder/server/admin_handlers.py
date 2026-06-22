"""Admin (mutating) and audit handlers for the HTTP API (Phase 7).

Same contract as the read handlers — ``(ctx, params, query) -> (status, body)``
and no business logic (each calls an enterprise service). These back the
``DELETE``/``POST`` admin routes and the audit-read route. See
adrs/0010-data-governance.md.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.retention import RetentionPolicy
from agent_recorder.serialization.audit_codec import audit_to_dict
from agent_recorder.server.handlers import ApiContext


def erase_trace(
    ctx: ApiContext, params: dict[str, str], _query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    if not ctx.retention_service.erase_trace(TraceId(params["id"])):
        return 404, {"error": f"trace not found: {params['id']}"}
    return 200, {"erased": params["id"]}


def retention_sweep(
    ctx: ApiContext, _params: dict[str, str], query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    policy = _policy_from_query(query, ctx.retention_policy)
    result = ctx.retention_service.sweep(policy)
    return 200, {
        "scanned": result.scanned,
        "deleted_traces": list(result.deleted_traces),
        "deleted_snapshots": list(result.deleted_snapshots),
        "deleted_count": result.deleted_count,
    }


def compliance_export(
    ctx: ApiContext, _params: dict[str, str], query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    # ``Path(...).name`` strips any directory component to prevent traversal.
    name = Path(query.get("name", "compliance-export.zip")).name
    out = str(Path(ctx.export_dir) / name)
    manifest = ctx.compliance_exporter.export(out, generated_by="api")
    return 200, {"output": out, "manifest": manifest}


def audit_read(
    ctx: ApiContext, _params: dict[str, str], query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    limit = _int_or_none(query.get("limit"))
    events = ctx.audit_logger.read(limit)
    return 200, {"events": [audit_to_dict(e) for e in events]}


def _policy_from_query(
    query: dict[str, str], default: RetentionPolicy
) -> RetentionPolicy:
    age = _int_or_none(query.get("max_age_seconds"))
    count = _int_or_none(query.get("max_count"))
    if age is None and count is None:
        return default
    return RetentionPolicy(max_age_seconds=age, max_count=count)


def _int_or_none(raw: str | None) -> int | None:
    if raw is None:
        return None
    try:
        return int(raw)
    except ValueError:
        raise ValueError(f"expected an integer, got {raw!r}") from None
