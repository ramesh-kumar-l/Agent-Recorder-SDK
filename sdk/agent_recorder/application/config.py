"""Configuration and dependency wiring.

``Config`` is the user-facing settings object; ``build_recorder`` is the
composition root that selects adapters for those settings. This is the only
place that knows which concrete adapter implements each port.
See project-memory-bank/13-api-contracts.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from agent_recorder.adapters.export.json_exporter import JsonExporter
from agent_recorder.adapters.storage.local_json_store import LocalJSONStore
from agent_recorder.adapters.storage.local_snapshot_store import LocalSnapshotStore
from agent_recorder.adapters.system_clock import SystemClock
from agent_recorder.adapters.ulid_id_gen import UlidIdGen
from agent_recorder.application.diff.engine import DiffEngine
from agent_recorder.application.rca.engine import RcaEngine
from agent_recorder.application.recorder import Recorder
from agent_recorder.application.replay.engine import ReplayEngine
from agent_recorder.application.snapshot.engine import SnapshotEngine
from agent_recorder.domain.errors import ConfigurationError
from agent_recorder.ports.exporter import Exporter
from agent_recorder.ports.redactor import Redactor
from agent_recorder.redaction.default_redactor import DefaultRedactor, NoopRedactor

_STORES = {"local-json"}
_EXPORTERS = {"json"}


@dataclass(slots=True)
class Config:
    """User-facing recorder settings (see ``ar.configure``)."""

    store: str = "local-json"
    path: str = ".agent-recorder"
    redact: list[str] = field(default_factory=list)
    redaction_enabled: bool = True
    export: list[str] = field(default_factory=lambda: ["json"])
    sampling: float = 1.0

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


def build_recorder(config: Config) -> Recorder:
    """Compose a Recorder from a validated Config (the composition root)."""
    config.validate()
    clock = SystemClock()
    store = LocalJSONStore(config.path)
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
        store=LocalJSONStore(config.path),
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
        store=LocalJSONStore(config.path),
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
        store=LocalJSONStore(config.path),
        replay_engine=build_replay_engine(config),
    )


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
    return exporters
