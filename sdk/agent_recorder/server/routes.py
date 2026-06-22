"""The HTTP route table: method + path + required permission + handler (Phase 7).

Read routes carry the Phase 6 contract; admin routes (``DELETE``/``POST``) and
the audit route are new. ``health`` is public (``None`` permission) so liveness
probes need no token. See adrs/0009-enterprise-rbac.md.
"""

from __future__ import annotations

from agent_recorder.domain.rbac import Permission
from agent_recorder.server import admin_handlers, handlers, metrics_handler
from agent_recorder.server.auth import Route

ROUTE_TABLE: list[Route] = [
    Route("GET", "/api/health", None, "health", handlers.health),
    Route("GET", "/metrics", None, "metrics", metrics_handler.get_metrics),
    Route("GET", "/api/traces", Permission.READ, "trace.list", handlers.list_traces),
    Route("GET", "/api/traces/{id}", Permission.READ, "trace.read", handlers.get_trace),
    Route(
        "GET",
        "/api/traces/{id}/replay",
        Permission.REPLAY,
        "trace.replay",
        handlers.get_replay,
    ),
    Route("GET", "/api/traces/{id}/rca", Permission.RCA, "trace.rca", handlers.get_rca),
    Route("GET", "/api/diff", Permission.DIFF, "trace.diff", handlers.get_diff),
    Route(
        "GET", "/api/snapshots", Permission.READ, "snapshot.list", handlers.list_snapshots
    ),
    Route(
        "GET",
        "/api/snapshots/{id}",
        Permission.READ,
        "snapshot.read",
        handlers.get_snapshot,
    ),
    Route("GET", "/api/audit", Permission.ADMIN, "audit.read", admin_handlers.audit_read),
    Route(
        "DELETE",
        "/api/traces/{id}",
        Permission.ERASE,
        "trace.erase",
        admin_handlers.erase_trace,
    ),
    Route(
        "POST",
        "/api/admin/retention/sweep",
        Permission.RETENTION,
        "retention.sweep",
        admin_handlers.retention_sweep,
    ),
    Route(
        "POST",
        "/api/admin/export",
        Permission.EXPORT,
        "compliance.export",
        admin_handlers.compliance_export,
    ),
]
