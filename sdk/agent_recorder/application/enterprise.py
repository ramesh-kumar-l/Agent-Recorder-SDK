"""Composition of Phase 7 enterprise services (the enterprise composition root).

Mirrors ``config.py`` for the enterprise capabilities: authorization, audit,
retention and compliance export. Kept separate so ``config.py`` stays focused on
the capture/analysis engines. See adrs/0009-enterprise-rbac.md.
"""

from __future__ import annotations

from agent_recorder.adapters.audit.jsonl_audit_sink import JsonlAuditSink
from agent_recorder.adapters.auth.static_token_provider import StaticTokenAuthProvider
from agent_recorder.adapters.storage.local_snapshot_store import LocalSnapshotStore
from agent_recorder.adapters.system_clock import SystemClock
from agent_recorder.adapters.ulid_id_gen import UlidIdGen
from agent_recorder.application.compliance.export import ComplianceExporter
from agent_recorder.application.config import Config, _build_trace_store
from agent_recorder.application.retention.service import RetentionService
from agent_recorder.application.security.audit_log import AuditLogger
from agent_recorder.application.security.authorizer import Authorizer
from agent_recorder.domain.retention import RetentionPolicy
from agent_recorder.ports.audit_sink import AuditSink
from agent_recorder.ports.auth import AuthProvider


def build_authorizer(_config: Config) -> Authorizer:
    return Authorizer()


def build_auth_provider(config: Config) -> StaticTokenAuthProvider:
    return StaticTokenAuthProvider.from_spec(config.auth_tokens)


def build_audit_sink(config: Config) -> AuditSink:
    return JsonlAuditSink(config.path)


def build_audit_logger(config: Config, sink: AuditSink | None = None) -> AuditLogger:
    clock = SystemClock()
    return AuditLogger(
        sink or build_audit_sink(config),
        clock,
        UlidIdGen(clock),
        enabled=config.audit_enabled,
    )


def build_retention_service(config: Config) -> RetentionService:
    config.validate()
    return RetentionService(
        trace_store=_build_trace_store(config),
        snapshot_store=LocalSnapshotStore(config.path),
        clock=SystemClock(),
    )


def build_compliance_exporter(
    config: Config, sink: AuditSink | None = None
) -> ComplianceExporter:
    config.validate()
    return ComplianceExporter(
        trace_store=_build_trace_store(config),
        audit_sink=sink or build_audit_sink(config),
        clock=SystemClock(),
    )


def retention_policy(config: Config) -> RetentionPolicy:
    return RetentionPolicy(
        max_age_seconds=config.retention_max_age_seconds,
        max_count=config.retention_max_count,
    )


# Re-exported for callers that wire their own auth/audit.
__all__ = [
    "AuthProvider",
    "build_audit_logger",
    "build_audit_sink",
    "build_auth_provider",
    "build_authorizer",
    "build_compliance_exporter",
    "build_retention_service",
    "retention_policy",
]
