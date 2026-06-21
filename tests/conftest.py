"""Shared fixtures: deterministic recorders backed by a temp local store."""

from __future__ import annotations

from pathlib import Path

import pytest

from agent_recorder.adapters.export.json_exporter import JsonExporter
from agent_recorder.adapters.storage.local_json_store import LocalJSONStore
from agent_recorder.adapters.storage.local_snapshot_store import LocalSnapshotStore
from agent_recorder.application.diff.engine import DiffEngine
from agent_recorder.application.rca.engine import RcaEngine
from agent_recorder.application.recorder import Recorder
from agent_recorder.application.replay.engine import ReplayEngine
from agent_recorder.application.snapshot.engine import SnapshotEngine
from agent_recorder.ports.redactor import Redactor
from agent_recorder.redaction.default_redactor import DefaultRedactor, NoopRedactor
from agent_recorder.testing import FrozenClock, SequenceIdGen


@pytest.fixture
def store_path(tmp_path: Path) -> Path:
    return tmp_path / ".agent-recorder"


def _make_recorder(path: Path, redactor) -> Recorder:  # type: ignore[no-untyped-def]
    return Recorder(
        clock=FrozenClock(start_ns=1_700_000_000_000_000_000),
        id_gen=SequenceIdGen(time_ms=1),
        store=LocalJSONStore(path),
        redactor=redactor,
        exporters=[JsonExporter()],
    )


@pytest.fixture
def recorder(store_path: Path) -> Recorder:
    """Deterministic recorder with default redaction enabled."""
    return _make_recorder(store_path, DefaultRedactor())


@pytest.fixture
def recorder_plain(store_path: Path) -> Recorder:
    """Deterministic recorder with redaction disabled (byte-stable traces)."""
    return _make_recorder(store_path, NoopRedactor())


def make_replay_engine(path: Path) -> ReplayEngine:
    """Deterministic replay engine over the given store (byte-stable sessions)."""
    return ReplayEngine(
        clock=FrozenClock(start_ns=1_800_000_000_000_000_000),
        id_gen=SequenceIdGen(time_ms=2),
        store=LocalJSONStore(path),
    )


@pytest.fixture
def replay_engine(store_path: Path) -> ReplayEngine:
    return make_replay_engine(store_path)


def make_diff_engine(path: Path) -> DiffEngine:
    """Deterministic diff engine over the given store (byte-stable diffs)."""
    return DiffEngine(
        clock=FrozenClock(start_ns=1_900_000_000_000_000_000),
        id_gen=SequenceIdGen(time_ms=3),
        store=LocalJSONStore(path),
    )


@pytest.fixture
def diff_engine(store_path: Path) -> DiffEngine:
    return make_diff_engine(store_path)


def make_snapshot_engine(
    path: Path, *, redactor: Redactor | None = None
) -> SnapshotEngine:
    """Deterministic snapshot engine over the given store (byte-stable snapshots)."""
    return SnapshotEngine(
        clock=FrozenClock(start_ns=2_000_000_000_000_000_000),
        id_gen=SequenceIdGen(time_ms=4),
        redactor=redactor or NoopRedactor(),
        store=LocalSnapshotStore(path),
    )


@pytest.fixture
def snapshot_engine(store_path: Path) -> SnapshotEngine:
    return make_snapshot_engine(store_path)


def make_rca_engine(path: Path) -> RcaEngine:
    """Deterministic RCA engine over the given store (byte-stable reports)."""
    return RcaEngine(
        clock=FrozenClock(start_ns=2_100_000_000_000_000_000),
        id_gen=SequenceIdGen(time_ms=5),
        store=LocalJSONStore(path),
        replay_engine=make_replay_engine(path),
    )


@pytest.fixture
def rca_engine(store_path: Path) -> RcaEngine:
    return make_rca_engine(store_path)
