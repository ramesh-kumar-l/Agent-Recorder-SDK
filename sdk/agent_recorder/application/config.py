"""Configuration and dependency wiring.

``Config`` is the user-facing settings object; ``build_recorder`` is the
composition root that selects adapters for those settings. This is the only
place that knows which concrete adapter implements each port.
See project-memory-bank/13-api-contracts.md.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from agent_recorder.adapters.crypto.fernet_encryptor import FernetEncryptor
from agent_recorder.adapters.crypto.null_encryptor import NullEncryptor
from agent_recorder.adapters.export.json_exporter import JsonExporter
from agent_recorder.adapters.export.otel_exporter import OtelExporter
from agent_recorder.adapters.json_serializer import JsonSerializer
from agent_recorder.adapters.storage.buffered_trace_store import BufferedTraceStore
from agent_recorder.adapters.storage.connection_pool import (
    pooled_postgres_store,
    pooled_sqlite_store,
)
from agent_recorder.adapters.storage.encrypting_serializer import EncryptingSerializer
from agent_recorder.adapters.storage.local_json_store import LocalJSONStore
from agent_recorder.adapters.storage.local_snapshot_store import LocalSnapshotStore
from agent_recorder.adapters.storage.sql_trace_store import postgres_store, sqlite_store
from agent_recorder.adapters.system_clock import SystemClock
from agent_recorder.adapters.ulid_id_gen import UlidIdGen
from agent_recorder.application.diff.engine import DiffEngine
from agent_recorder.application.rca.engine import RcaEngine
from agent_recorder.application.recorder import Recorder
from agent_recorder.application.replay.engine import ReplayEngine
from agent_recorder.application.snapshot.engine import SnapshotEngine
from agent_recorder.domain.errors import ConfigurationError
from agent_recorder.ports.encryptor import Encryptor
from agent_recorder.ports.exporter import Exporter
from agent_recorder.ports.redactor import Redactor
from agent_recorder.ports.serializer import Serializer
from agent_recorder.ports.store import TraceStore
from agent_recorder.redaction.default_redactor import DefaultRedactor, NoopRedactor

_STORES = {"local-json", "sqlite", "postgres"}
_EXPORTERS = {"json", "otlp-json"}
_ENCRYPTION = {"none", "fernet"}
_KEY_ENV = "AGENT_RECORDER_ENCRYPTION_KEY"


@dataclass(slots=True)
class Config:
    """User-facing recorder settings (see ``ar.configure``)."""

    store: str = "local-json"
    path: str = ".agent-recorder"
    redact: list[str] = field(default_factory=list)
    redaction_enabled: bool = True
    export: list[str] = field(default_factory=lambda: ["json"])
    sampling: float = 1.0
    # -- Phase 7 (enterprise) ----------------------------------------------
    dsn: str = ""  # Postgres connection string when store == "postgres"
    encryption: str = "none"  # "none" | "fernet"
    encryption_key: str = ""  # Fernet key; falls back to AGENT_RECORDER_ENCRYPTION_KEY
    retention_max_age_seconds: int | None = None
    retention_max_count: int | None = None
    auth_enabled: bool = False
    auth_tokens: dict[str, dict[str, object]] = field(default_factory=dict)
    audit_enabled: bool = True
    # -- Phase 8 (performance & scale) ------------------------------------
    pool_size: int = 0  # >0 enables connection pooling for sqlite/postgres
    write_buffer_workers: int = 0  # >0 enables async write path
    otel_endpoint: str = ""  # OTLP/HTTP endpoint, e.g. http://localhost:4318/v1/traces
    otel_service_name: str = "agent-recorder"  # OTel resource service.name
    # -- Phase 9 (multi-tenant SaaS / production ops) ---------------------
    multi_tenant_enabled: bool = False  # enable X-Tenant-Id routing
    rate_limit_rps: float = 0.0  # >0 enables per-principal token-bucket rate limiting
    metrics_enabled: bool = True  # expose /metrics in Prometheus text format

    def validate(self) -> None:
        if self.store not in _STORES:
            raise ConfigurationError(
                f"unknown store {self.store!r}; supported: {sorted(_STORES)}"
            )
        unknown = set(self.export) - _EXPORTERS
        if unknown:
            raise ConfigurationError(
                f"unknown exporters {sorted(unknown)}; supported: {sorted(_EXPORTERS)}"
            )
        if not 0.0 <= self.sampling <= 1.0:
            raise ConfigurationError("sampling must be between 0.0 and 1.0")
        if self.store == "postgres" and not self.dsn:
            raise ConfigurationError("postgres store requires a 'dsn'")
        if self.encryption not in _ENCRYPTION:
            raise ConfigurationError(
                f"unknown encryption {self.encryption!r}; supported: {sorted(_ENCRYPTION)}"
            )
        if self.encryption == "fernet" and not self._resolved_key():
            raise ConfigurationError(
                f"encryption 'fernet' requires 'encryption_key' or ${_KEY_ENV}"
            )

    def _resolved_key(self) -> str:
        return self.encryption_key or os.environ.get(_KEY_ENV, "")


def build_recorder(config: Config) -> Recorder:
    """Compose a Recorder from a validated Config (the composition root)."""
    config.validate()
    clock = SystemClock()
    store = _build_trace_store(config)
    redactor = _build_redactor(config)
    exporters = _build_exporters(config)
    return Recorder(
        clock=clock,
        id_gen=UlidIdGen(clock),
        store=store,
        redactor=redactor,
        exporters=exporters,
        sampling=config.sampling,
    )


def build_replay_engine(config: Config) -> ReplayEngine:
    """Compose a ReplayEngine from a validated Config (the composition root).

    Reads the same trace store the Recorder writes to; replay needs only a
    clock, an id generator and read access to stored traces.
    """
    config.validate()
    clock = SystemClock()
    return ReplayEngine(
        clock=clock,
        id_gen=UlidIdGen(clock),
        store=_build_trace_store(config),
    )


def build_diff_engine(config: Config) -> DiffEngine:
    """Compose a DiffEngine from a validated Config (the composition root).

    Reads the same trace store the Recorder writes to; diffing needs only a
    clock, an id generator and read access to stored traces.
    """
    config.validate()
    clock = SystemClock()
    return DiffEngine(
        clock=clock,
        id_gen=UlidIdGen(clock),
        store=_build_trace_store(config),
    )


def build_snapshot_engine(config: Config) -> SnapshotEngine:
    """Compose a SnapshotEngine from a validated Config (the composition root).

    Snapshots are redacted before persistence (same redactor as the Recorder)
    and written to a sibling ``snapshots/`` directory in the same store root.
    """
    config.validate()
    clock = SystemClock()
    return SnapshotEngine(
        clock=clock,
        id_gen=UlidIdGen(clock),
        redactor=_build_redactor(config),
        store=LocalSnapshotStore(config.path),
    )


def build_rca_engine(config: Config) -> RcaEngine:
    """Compose an RcaEngine from a validated Config (the composition root).

    RCA is replay-assisted: it reconstructs the trace through a ReplayEngine over
    the same store the Recorder writes to. It needs only a clock, an id generator
    and read access to stored traces — no new persistence.
    """
    config.validate()
    clock = SystemClock()
    return RcaEngine(
        clock=clock,
        id_gen=UlidIdGen(clock),
        store=_build_trace_store(config),
        replay_engine=build_replay_engine(config),
    )


def _build_trace_store(config: Config) -> TraceStore:
    """Select the trace store backend, wrapping with encryption then buffering.

    Encryption is applied at the serializer layer (composes with every backend).
    Connection pooling is applied to SQL stores when pool_size > 0.
    Async write buffering is applied last when write_buffer_workers > 0.
    """
    serializer = _build_serializer(config)
    sqlite_path = str(Path(config.path) / "traces.sqlite")
    if config.store == "local-json":
        store: TraceStore = LocalJSONStore(config.path, serializer=serializer)
    elif config.store == "sqlite":
        if config.pool_size > 0:
            store = pooled_sqlite_store(
                sqlite_path, pool_size=config.pool_size, serializer=serializer
            )
        else:
            store = sqlite_store(sqlite_path, serializer=serializer)
    elif config.store == "postgres":
        if config.pool_size > 0:
            store = pooled_postgres_store(
                config.dsn, pool_size=config.pool_size, serializer=serializer
            )
        else:
            store = postgres_store(config.dsn, serializer=serializer)
    else:
        raise ConfigurationError(f"unknown store {config.store!r}")
    if config.write_buffer_workers > 0:
        store = BufferedTraceStore(store, max_workers=config.write_buffer_workers)
    return store


def _build_serializer(config: Config) -> Serializer:
    base: Serializer = JsonSerializer()
    encryptor = _build_encryptor(config)
    if isinstance(encryptor, NullEncryptor):
        return base
    return EncryptingSerializer(base, encryptor)


def _build_encryptor(config: Config) -> Encryptor:
    if config.encryption == "none":
        return NullEncryptor()
    if config.encryption == "fernet":
        return FernetEncryptor(config._resolved_key())
    raise ConfigurationError(f"unknown encryption {config.encryption!r}")


def _build_redactor(config: Config) -> Redactor:
    if not config.redaction_enabled:
        return NoopRedactor()
    if config.redact:
        return DefaultRedactor.from_rules(config.redact)
    return DefaultRedactor()


def _build_exporters(config: Config) -> list[Exporter]:
    exporters: list[Exporter] = []
    for name in config.export:
        if name == "json":
            exporters.append(JsonExporter())
        elif name == "otlp-json":
            endpoint = config.otel_endpoint or "http://localhost:4318/v1/traces"
            exporters.append(OtelExporter(endpoint=endpoint, service_name=config.otel_service_name))
    return exporters
