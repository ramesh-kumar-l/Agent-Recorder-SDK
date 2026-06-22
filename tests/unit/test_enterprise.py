"""Unit tests for Phase 7 enterprise features.

Covers: RBAC domain objects, Authorizer, StaticTokenAuthProvider,
NullEncryptor, EncryptingSerializer, RetentionPolicy/Result/Service,
JsonlAuditSink, AuditLogger, and ComplianceExporter.
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any

import pytest

from agent_recorder.adapters.audit.jsonl_audit_sink import JsonlAuditSink
from agent_recorder.adapters.auth.static_token_provider import StaticTokenAuthProvider
from agent_recorder.adapters.crypto.null_encryptor import NullEncryptor
from agent_recorder.adapters.storage.encrypting_serializer import EncryptingSerializer
from agent_recorder.adapters.storage.local_json_store import LocalJSONStore
from agent_recorder.adapters.storage.local_snapshot_store import LocalSnapshotStore
from agent_recorder.application.compliance.export import ComplianceExporter
from agent_recorder.application.retention.service import RetentionService
from agent_recorder.application.security.audit_log import AuditLogger
from agent_recorder.application.security.authorizer import Authorizer
from agent_recorder.domain.audit import AuditEvent
from agent_recorder.domain.errors import (
    AuthorizationError,
    ConfigurationError,
)
from agent_recorder.domain.rbac import (
    ADMIN,
    ANALYST,
    VIEWER,
    Permission,
    Principal,
    role_by_name,
)
from agent_recorder.domain.retention import RetentionPolicy, RetentionResult
from agent_recorder.serialization.audit_codec import audit_from_dict, audit_to_dict
from agent_recorder.testing import FrozenClock, SequenceIdGen

# ---------------------------------------------------------------------------
# RBAC domain objects
# ---------------------------------------------------------------------------


def test_permission_values() -> None:
    assert Permission.READ.value == "read"
    assert Permission.ADMIN.value == "admin"


def test_role_grants_explicit() -> None:
    assert VIEWER.grants(Permission.READ)
    assert not VIEWER.grants(Permission.REPLAY)


def test_admin_role_grants_everything() -> None:
    for perm in Permission:
        assert ADMIN.grants(perm), f"ADMIN should grant {perm}"


def test_analyst_grants_read_and_replay() -> None:
    assert ANALYST.grants(Permission.READ)
    assert ANALYST.grants(Permission.REPLAY)
    assert ANALYST.grants(Permission.DIFF)
    assert not ANALYST.grants(Permission.ERASE)
    assert not ANALYST.grants(Permission.RETENTION)


def test_principal_has_permission() -> None:
    p = Principal("alice", (VIEWER,))
    assert p.has(Permission.READ)
    assert not p.has(Permission.REPLAY)


def test_principal_no_roles_has_nothing() -> None:
    p = Principal("ghost", ())
    for perm in Permission:
        assert not p.has(perm)


def test_principal_admin_role_has_everything() -> None:
    p = Principal("root", (ADMIN,))
    for perm in Permission:
        assert p.has(perm)


def test_role_by_name_builtin() -> None:
    assert role_by_name("viewer") is VIEWER
    assert role_by_name("analyst") is ANALYST
    assert role_by_name("admin") is ADMIN


def test_role_by_name_unknown() -> None:
    with pytest.raises(ConfigurationError, match="unknown role"):
        role_by_name("superuser")


# ---------------------------------------------------------------------------
# Authorizer
# ---------------------------------------------------------------------------


def test_authorizer_allows_permitted_principal() -> None:
    auth = Authorizer()
    p = Principal("alice", (ANALYST,))
    auth.require(p, Permission.READ)  # should not raise


def test_authorizer_rejects_lacking_permission() -> None:
    auth = Authorizer()
    p = Principal("alice", (VIEWER,))
    with pytest.raises(AuthorizationError, match="lacks permission"):
        auth.require(p, Permission.ERASE)


def test_authorizer_admin_passes_all() -> None:
    auth = Authorizer()
    p = Principal("root", (ADMIN,))
    for perm in Permission:
        auth.require(p, perm)  # none should raise


# ---------------------------------------------------------------------------
# StaticTokenAuthProvider
# ---------------------------------------------------------------------------


def test_static_token_correct() -> None:
    provider = StaticTokenAuthProvider({"secret": Principal("alice", (VIEWER,))})
    principal = provider.authenticate("secret")
    assert principal is not None
    assert principal.id == "alice"


def test_static_token_wrong_token() -> None:
    provider = StaticTokenAuthProvider({"secret": Principal("alice", (VIEWER,))})
    assert provider.authenticate("wrong") is None


def test_static_token_none_token() -> None:
    provider = StaticTokenAuthProvider({"secret": Principal("alice", (VIEWER,))})
    assert provider.authenticate(None) is None


def test_static_token_from_spec() -> None:
    spec: dict[str, Any] = {
        "tok1": {"id": "alice", "roles": ["viewer"]},
        "tok2": {"id": "bob", "roles": ["analyst"]},
    }
    provider = StaticTokenAuthProvider.from_spec(spec)
    p1 = provider.authenticate("tok1")
    p2 = provider.authenticate("tok2")
    assert p1 is not None and p1.id == "alice"
    assert p2 is not None and p2.has(Permission.REPLAY)


def test_static_token_from_spec_bad_role() -> None:
    spec: dict[str, Any] = {"tok": {"id": "x", "roles": ["superuser"]}}
    with pytest.raises(ConfigurationError):
        StaticTokenAuthProvider.from_spec(spec)


# ---------------------------------------------------------------------------
# NullEncryptor
# ---------------------------------------------------------------------------


def test_null_encryptor_passthrough() -> None:
    enc = NullEncryptor()
    assert enc.name == "null"
    data = b"hello world"
    assert enc.encrypt(data) == data
    assert enc.decrypt(data) == data


# ---------------------------------------------------------------------------
# EncryptingSerializer
# ---------------------------------------------------------------------------


class _XorEncryptor:
    name = "xor"

    def encrypt(self, plaintext: bytes) -> bytes:
        return bytes(b ^ 0xFF for b in plaintext)

    def decrypt(self, ciphertext: bytes) -> bytes:
        return bytes(b ^ 0xFF for b in ciphertext)


def test_encrypting_serializer_round_trip(tmp_path: Path) -> None:
    from agent_recorder.adapters.json_serializer import JsonSerializer
    from agent_recorder.application.config import Config, build_recorder

    path = str(tmp_path / "store")
    rec = build_recorder(Config(path=path))
    with rec.record("test-agent"):
        pass
    ids = rec.list_ids()
    trace = rec.get(ids[0])
    assert trace is not None

    inner = JsonSerializer()
    enc_ser = EncryptingSerializer(inner, _XorEncryptor())  # type: ignore[arg-type]

    encrypted = enc_ser.to_bytes(trace)
    plain_bytes = inner.to_bytes(trace)
    assert encrypted != plain_bytes  # must differ when encrypted
    recovered = enc_ser.from_bytes(encrypted)
    assert recovered.trace_id == trace.trace_id


def test_encrypting_serializer_null_is_identity(tmp_path: Path) -> None:
    from agent_recorder.adapters.json_serializer import JsonSerializer
    from agent_recorder.application.config import Config, build_recorder

    path = str(tmp_path / "store")
    rec = build_recorder(Config(path=path))
    with rec.record("agent"):
        pass
    trace = rec.get(rec.list_ids()[0])
    assert trace is not None

    inner = JsonSerializer()
    enc_ser = EncryptingSerializer(inner, NullEncryptor())
    assert enc_ser.to_bytes(trace) == inner.to_bytes(trace)


# ---------------------------------------------------------------------------
# RetentionPolicy / RetentionResult
# ---------------------------------------------------------------------------


def test_retention_policy_is_noop_when_empty() -> None:
    assert RetentionPolicy().is_noop
    assert not RetentionPolicy(max_count=10).is_noop
    assert not RetentionPolicy(max_age_seconds=3600).is_noop


def test_retention_result_deleted_count() -> None:
    r = RetentionResult(scanned=5, deleted_traces=("a", "b"), deleted_snapshots=("c",))
    assert r.deleted_count == 3


# ---------------------------------------------------------------------------
# RetentionService
# ---------------------------------------------------------------------------


def test_retention_sweep_noop(tmp_path: Path) -> None:
    store_path = tmp_path / "s"
    svc = RetentionService(
        trace_store=LocalJSONStore(store_path),
        snapshot_store=LocalSnapshotStore(store_path),
        clock=FrozenClock(start_ns=0),
    )
    result = svc.sweep(RetentionPolicy())
    assert result.scanned == 0
    assert result.deleted_count == 0


def test_retention_service_erase_existing(tmp_path: Path) -> None:
    from agent_recorder.application.config import Config, build_recorder

    path = str(tmp_path / "s")
    rec = build_recorder(Config(path=path))
    with rec.record("agent"):
        pass
    tid = rec.list_ids()[0]

    svc = RetentionService(
        trace_store=LocalJSONStore(Path(path)),
        snapshot_store=LocalSnapshotStore(Path(path)),
        clock=FrozenClock(start_ns=0),
    )
    assert svc.erase_trace(tid)
    assert rec.get(tid) is None


def test_retention_service_erase_missing(tmp_path: Path) -> None:
    store_path = tmp_path / "s"
    svc = RetentionService(
        trace_store=LocalJSONStore(store_path),
        snapshot_store=LocalSnapshotStore(store_path),
        clock=FrozenClock(start_ns=0),
    )
    fake_id = SequenceIdGen(time_ms=1).new_trace_id()
    assert not svc.erase_trace(fake_id)


def test_retention_sweep_by_max_count(tmp_path: Path) -> None:
    from agent_recorder.application.config import Config, build_recorder

    path = str(tmp_path / "s")
    rec = build_recorder(Config(path=path))
    for _ in range(3):
        with rec.record("agent"):
            pass

    svc = RetentionService(
        trace_store=LocalJSONStore(Path(path)),
        snapshot_store=LocalSnapshotStore(Path(path)),
        clock=FrozenClock(start_ns=0),
    )
    result = svc.sweep(RetentionPolicy(max_count=1))
    assert result.deleted_count == 2
    assert len(rec.list_ids()) == 1


# ---------------------------------------------------------------------------
# AuditEvent codec
# ---------------------------------------------------------------------------


def test_audit_codec_round_trip() -> None:
    event = AuditEvent(
        event_id="ev1",
        occurred_at=1_000_000,
        principal_id="alice",
        action="trace.read",
        resource="abc",
        outcome="ok",
        detail={"method": "GET"},
    )
    d = audit_to_dict(event)
    assert d["principal_id"] == "alice"
    recovered = audit_from_dict(d)
    assert recovered == event


# ---------------------------------------------------------------------------
# JsonlAuditSink
# ---------------------------------------------------------------------------


def test_jsonl_audit_sink_record_and_read(tmp_path: Path) -> None:
    sink = JsonlAuditSink(str(tmp_path))
    event = AuditEvent(
        event_id="e1",
        occurred_at=1_000,
        principal_id="alice",
        action="trace.read",
        resource="x",
        outcome="ok",
        detail={},
    )
    sink.record(event)
    events = sink.read()
    assert len(events) == 1
    assert events[0].principal_id == "alice"


def test_jsonl_audit_sink_newest_first(tmp_path: Path) -> None:
    sink = JsonlAuditSink(str(tmp_path))
    for i in range(3):
        sink.record(
            AuditEvent(
                event_id=f"e{i}",
                occurred_at=i,
                principal_id="u",
                action="a",
                resource="r",
                outcome="ok",
                detail={},
            )
        )
    events = sink.read()
    assert [e.event_id for e in events] == ["e2", "e1", "e0"]


def test_jsonl_audit_sink_limit(tmp_path: Path) -> None:
    sink = JsonlAuditSink(str(tmp_path))
    for i in range(5):
        sink.record(
            AuditEvent(
                event_id=f"e{i}",
                occurred_at=i,
                principal_id="u",
                action="a",
                resource="r",
                outcome="ok",
                detail={},
            )
        )
    assert len(sink.read(limit=2)) == 2


def test_jsonl_audit_sink_empty_returns_empty(tmp_path: Path) -> None:
    sink = JsonlAuditSink(str(tmp_path))
    assert sink.read() == []


# ---------------------------------------------------------------------------
# AuditLogger
# ---------------------------------------------------------------------------


def test_audit_logger_swallows_sink_failure(tmp_path: Path) -> None:
    """AuditLogger must never raise even if the sink explodes."""

    class _FailSink:
        def record(self, event: AuditEvent) -> None:
            raise OSError("disk full")

        def read(self, limit: int | None = None) -> list[AuditEvent]:
            return []

    clock = FrozenClock(start_ns=0)
    id_gen = SequenceIdGen(time_ms=1)
    logger = AuditLogger(_FailSink(), clock, id_gen)  # type: ignore[arg-type]
    logger.record(
        principal_id="alice", action="trace.read", resource="x", outcome="ok"
    )  # must not raise


# ---------------------------------------------------------------------------
# ComplianceExporter
# ---------------------------------------------------------------------------


def test_compliance_export_creates_zip(tmp_path: Path) -> None:
    from agent_recorder.application.config import Config, build_recorder

    store_path = str(tmp_path / "store")
    rec = build_recorder(Config(path=store_path))
    with rec.record("agent"):
        pass

    sink = JsonlAuditSink(store_path)
    sink.record(
        AuditEvent(
            event_id="ev1",
            occurred_at=1000,
            principal_id="alice",
            action="trace.read",
            resource="x",
            outcome="ok",
            detail={},
        )
    )

    exporter = ComplianceExporter(
        trace_store=LocalJSONStore(Path(store_path)),
        audit_sink=sink,
        clock=FrozenClock(start_ns=1_700_000_000_000_000_000),
    )
    out = str(tmp_path / "export.zip")
    manifest = exporter.export(out)

    assert Path(out).exists()
    assert manifest["trace_count"] == 1
    assert manifest["audit_event_count"] == 1

    with zipfile.ZipFile(out) as zf:
        names = zf.namelist()
        assert "manifest.json" in names
        assert any(n.startswith("traces/") for n in names)
        assert "audit/audit.jsonl" in names
        m = json.loads(zf.read("manifest.json"))
        assert m["generated_by"] == "system"
