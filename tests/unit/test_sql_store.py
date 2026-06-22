"""Unit tests for SqlTraceStore (sqlite dialect, stdlib — zero extra deps).

Tests the full store contract: put, get, list, delete, upsert, schema creation,
and the postgres_store lazy-import guard (always raises DependencyError when
psycopg is absent). Tests use a file-backed SQLite in a temp directory because
sqlite :memory: creates a new database per connection.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from agent_recorder.adapters.storage.sql_trace_store import SqlTraceStore, sqlite_store
from agent_recorder.domain.errors import DependencyError
from agent_recorder.testing import SequenceIdGen


def _make_store(tmp_path: Path) -> SqlTraceStore:
    db_path = str(tmp_path / "traces.db")
    return sqlite_store(db_path)


def _make_trace(tmp_path: Path):  # type: ignore[no-untyped-def]
    from agent_recorder.application.config import Config, build_recorder

    rec = build_recorder(Config(path=str(tmp_path / "store")))
    with rec.record("agent"):
        pass
    tid = rec.list_ids()[0]
    return rec.get(tid)


def test_sql_put_and_get(tmp_path: Path) -> None:
    store = _make_store(tmp_path)
    trace = _make_trace(tmp_path)
    store.put(trace)
    got = store.get(trace.trace_id)
    assert got is not None
    assert got.trace_id == trace.trace_id


def test_sql_get_missing_returns_none(tmp_path: Path) -> None:
    store = _make_store(tmp_path)
    fake_id = SequenceIdGen(time_ms=999).new_trace_id()
    assert store.get(fake_id) is None


def test_sql_list_empty(tmp_path: Path) -> None:
    store = _make_store(tmp_path)
    assert store.list_ids() == []


def test_sql_list_returns_trace_ids(tmp_path: Path) -> None:
    store = _make_store(tmp_path)
    trace = _make_trace(tmp_path)
    store.put(trace)
    ids = store.list_ids()
    assert len(ids) == 1
    assert ids[0] == trace.trace_id


def test_sql_delete_existing(tmp_path: Path) -> None:
    store = _make_store(tmp_path)
    trace = _make_trace(tmp_path)
    store.put(trace)
    assert store.delete(trace.trace_id)
    assert store.get(trace.trace_id) is None


def test_sql_delete_missing_returns_false(tmp_path: Path) -> None:
    store = _make_store(tmp_path)
    fake_id = SequenceIdGen(time_ms=1).new_trace_id()
    assert not store.delete(fake_id)


def test_sql_upsert_overwrites(tmp_path: Path) -> None:
    """Calling put twice for same trace_id must not raise and must upsert."""
    store = _make_store(tmp_path)
    trace = _make_trace(tmp_path)
    store.put(trace)
    store.put(trace)  # second put = upsert
    assert len(store.list_ids()) == 1


def test_sqlite_store_file_backed_persists(tmp_path: Path) -> None:
    path = str(tmp_path / "traces.db")
    store1 = sqlite_store(path)
    trace = _make_trace(tmp_path)
    store1.put(trace)
    # Second handle to the same file — data must survive.
    store2 = sqlite_store(path)
    assert store2.get(trace.trace_id) is not None


def test_postgres_store_raises_dependency_error() -> None:
    """postgres_store must raise DependencyError (not ImportError) when psycopg absent."""
    import sys

    original = sys.modules.get("psycopg", None)
    sys.modules["psycopg"] = None  # type: ignore[assignment]
    try:
        from agent_recorder.adapters.storage.sql_trace_store import postgres_store

        with pytest.raises(DependencyError, match="postgres"):
            postgres_store("postgresql://localhost/test")
    finally:
        if original is None:
            sys.modules.pop("psycopg", None)
        else:
            sys.modules["psycopg"] = original
