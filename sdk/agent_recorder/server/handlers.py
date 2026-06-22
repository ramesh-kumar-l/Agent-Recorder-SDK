"""Route handlers for the read-only HTTP API (Phase 6).

The web layer holds no business logic: each handler calls an existing engine
and serializes the result with an existing codec. Handlers return
``(status_code, body_dict)`` and may raise the domain analysis errors
(``ReplayError``/``DiffError``/``RcaError``); the app maps those to 404.
See project-memory-bank/13-api-contracts.md.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from agent_recorder.adapters.metrics.registry import MetricsRegistry
from agent_recorder.adapters.multi_tenant.routing_store import TenantRoutingStore
from agent_recorder.adapters.rate_limit.token_bucket import TokenBucketRateLimiter
from agent_recorder.application.compliance.export import ComplianceExporter
from agent_recorder.application.config import (
    Config,
    build_diff_engine,
    build_rca_engine,
    build_recorder,
    build_replay_engine,
    build_snapshot_engine,
)
from agent_recorder.application.diff.engine import DiffEngine
from agent_recorder.application.enterprise import (
    build_audit_logger,
    build_audit_sink,
    build_auth_provider,
    build_authorizer,
    build_compliance_exporter,
    build_retention_service,
    retention_policy,
)
from agent_recorder.application.rca.engine import RcaEngine
from agent_recorder.application.recorder import Recorder
from agent_recorder.application.replay.engine import ReplayEngine
from agent_recorder.application.retention.service import RetentionService
from agent_recorder.application.security.audit_log import AuditLogger
from agent_recorder.application.security.authorizer import Authorizer
from agent_recorder.application.snapshot.engine import SnapshotEngine
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.rbac import ADMIN, Principal
from agent_recorder.domain.replay import ReplayMode
from agent_recorder.domain.retention import RetentionPolicy
from agent_recorder.domain.trace import Trace
from agent_recorder.ports.auth import AuthProvider
from agent_recorder.serialization.diff_codec import diff_to_dict
from agent_recorder.serialization.json_codec import trace_to_dict
from agent_recorder.serialization.rca_codec import rca_to_dict
from agent_recorder.serialization.replay_codec import replay_to_dict
from agent_recorder.serialization.snapshot_codec import snapshot_to_dict
from agent_recorder.serialization.timefmt import ns_to_iso


@dataclass(frozen=True, slots=True)
class ApiContext:
    """Engines and enterprise services shared across requests, built once."""

    recorder: Recorder
    replay_engine: ReplayEngine
    diff_engine: DiffEngine
    snapshot_engine: SnapshotEngine
    rca_engine: RcaEngine
    authorizer: Authorizer
    auth_provider: AuthProvider
    audit_logger: AuditLogger
    retention_service: RetentionService
    compliance_exporter: ComplianceExporter
    retention_policy: RetentionPolicy
    require_auth: bool
    export_dir: str
    anonymous: Principal
    # -- Phase 9 (multi-tenant SaaS) — all optional for backward compat -------
    tenant_routing_store: TenantRoutingStore | None = field(default=None)
    rate_limiter: TokenBucketRateLimiter | None = field(default=None)
    metrics: MetricsRegistry | None = field(default=None)
    multi_tenant_enabled: bool = field(default=False)
    rate_limit_rps: float = field(default=0.0)


def build_context(path: str, config: Config | None = None) -> ApiContext:
    """Compose all use-case engines and enterprise services for the server.

    Auth is off unless ``config.auth_enabled`` is set; with it off, requests run
    as a synthetic ``anonymous`` admin so the read API matches Phase 6 behaviour
    while still being audited. See adrs/0009-enterprise-rbac.md.
    """
    from agent_recorder.adapters.metrics.registry import MetricsRegistry
    from agent_recorder.adapters.multi_tenant.routing_store import (
        make_local_json_routing_store,
    )
    from agent_recorder.adapters.rate_limit.token_bucket import TokenBucketRateLimiter

    config = config or Config(path=path)
    sink = build_audit_sink(config)

    routing_store: TenantRoutingStore | None = None
    if config.multi_tenant_enabled:
        routing_store = make_local_json_routing_store(config.path)

    rate_limiter: TokenBucketRateLimiter | None = None
    if config.rate_limit_rps > 0.0:
        rate_limiter = TokenBucketRateLimiter(config.rate_limit_rps)

    metrics: MetricsRegistry | None = None
    if config.metrics_enabled:
        metrics = MetricsRegistry()

    return ApiContext(
        recorder=build_recorder(config),
        replay_engine=build_replay_engine(config),
        diff_engine=build_diff_engine(config),
        snapshot_engine=build_snapshot_engine(config),
        rca_engine=build_rca_engine(config),
        authorizer=build_authorizer(config),
        auth_provider=build_auth_provider(config),
        audit_logger=build_audit_logger(config, sink),
        retention_service=build_retention_service(config),
        compliance_exporter=build_compliance_exporter(config, sink),
        retention_policy=retention_policy(config),
        require_auth=config.auth_enabled,
        export_dir=str(Path(config.path) / "exports"),
        anonymous=Principal("anonymous", (ADMIN,)),
        tenant_routing_store=routing_store,
        rate_limiter=rate_limiter,
        metrics=metrics,
        multi_tenant_enabled=config.multi_tenant_enabled,
        rate_limit_rps=config.rate_limit_rps,
    )


Handler = Callable[
    [ApiContext, dict[str, str], dict[str, str]], tuple[int, dict[str, Any]]
]


def _trace_summary(trace: Trace) -> dict[str, Any]:
    return {
        "trace_id": str(trace.trace_id),
        "name": trace.name,
        "status": trace.status.value,
        "started_at": ns_to_iso(trace.started_at),
        "ended_at": None if trace.ended_at is None else ns_to_iso(trace.ended_at),
        "duration_ms": trace.totals.duration_ms,
        "span_count": len(trace.spans),
    }


def health(
    _ctx: ApiContext, _params: dict[str, str], _query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    return 200, {"status": "ok", "service": "agent-recorder"}


def list_traces(
    ctx: ApiContext, _params: dict[str, str], _query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for trace_id in ctx.recorder.list_ids():
        trace = ctx.recorder.get(trace_id)
        if trace is not None:
            items.append(_trace_summary(trace))
    return 200, {"traces": items}


def get_trace(
    ctx: ApiContext, params: dict[str, str], _query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    trace = ctx.recorder.get(TraceId(params["id"]))
    if trace is None:
        return 404, {"error": f"trace not found: {params['id']}"}
    return 200, trace_to_dict(trace)


def get_replay(
    ctx: ApiContext, params: dict[str, str], query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    mode = ReplayMode(query.get("mode", ReplayMode.RECONSTRUCTIVE.value))
    session = ctx.replay_engine.replay(TraceId(params["id"]), mode)
    return 200, replay_to_dict(session)


def get_rca(
    ctx: ApiContext, params: dict[str, str], _query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    report = ctx.rca_engine.analyze(TraceId(params["id"]))
    return 200, rca_to_dict(report)


def get_diff(
    ctx: ApiContext, _params: dict[str, str], query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    left = query.get("left")
    right = query.get("right")
    if not left or not right:
        return 400, {"error": "diff requires 'left' and 'right' query params"}
    result = ctx.diff_engine.diff(TraceId(left), TraceId(right))
    return 200, diff_to_dict(result)


def list_snapshots(
    ctx: ApiContext, _params: dict[str, str], _query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for snapshot_id in ctx.snapshot_engine.list_ids():
        snap = ctx.snapshot_engine.get(snapshot_id)
        if snap is None:
            continue
        items.append(
            {
                "snapshot_id": str(snapshot_id),
                "scope": snap.scope,
                "scopes": [s.value for s in snap.populated_scopes],
            }
        )
    return 200, {"snapshots": items}


def get_snapshot(
    ctx: ApiContext, params: dict[str, str], _query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    snap = ctx.snapshot_engine.get(TraceId(params["id"]))
    if snap is None:
        return 404, {"error": f"snapshot not found: {params['id']}"}
    return 200, snapshot_to_dict(snap)
