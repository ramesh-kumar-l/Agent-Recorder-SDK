"""Tests for SimpleConnectionPool (Phase 8)."""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

import pytest

from agent_recorder.adapters.storage.connection_pool import (
    SimpleConnectionPool,
    _PooledConnection,
    pooled_postgres_store,
    pooled_sqlite_store,
)
from agent_recorder.domain.errors import DependencyError

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _sqlite_factory(path: str):
    return lambda: sqlite3.connect(path)


# ---------------------------------------------------------------------------
# _PooledConnection
# ---------------------------------------------------------------------------


def test_pooled_connection_delegates_cursor(tmp_path: Path) -> None:
    db = str(tmp_path / "t.db")
    raw = sqlite3.connect(db)
    pool = SimpleConnectionPool(_sqlite_factory(db), size=1)
    # drain the pre-filled connection
    raw2 = pool._pool.get_nowait()
    raw2.close()
    pool._pool.put(raw)

    with pool() as conn:
        assert isinstance(conn, _PooledConnection)
        cur = conn.cursor()
        cur.execute("SELECT 1")
        assert cur.fetchone() == (1,)


def test_pooled_connection_close_returns_to_pool(tmp_path: Path) -> None:
    db = str(tmp_path / "t.db")
    pool = SimpleConnectionPool(_sqlite_factory(db), size=1)
    assert pool._pool.qsize() == 1
    conn = pool()
    assert pool._pool.qsize() == 0
    conn.close()
    assert pool._pool.qsize() == 1


def test_pool_context_manager_returns_on_exit(tmp_path: Path) -> None:
    db = str(tmp_path / "t.db")
    pool = SimpleConnectionPool(_sqlite_factory(db), size=2)
    with pool() as c1, pool() as c2:
        assert pool._pool.qsize() == 0
        assert c1 is not c2
    assert pool._pool.qsize() == 2


def test_pool_size_must_be_positive() -> None:
    with pytest.raises(ValueError, match=">= 1"):
        SimpleConnectionPool(lambda: None, size=0)


def test_pool_close_drains_connections(tmp_path: Path) -> None:
    db = str(tmp_path / "t.db")
    pool = SimpleConnectionPool(_sqlite_factory(db), size=3)
    pool.close()
    assert pool._pool.empty()


def test_pool_callable_protocol(tmp_path: Path) -> None:
    """Pool is callable — it implements Connect = Callable[[], connection]."""
    db = str(tmp_path / "t.db")
    pool = SimpleConnectionPool(_sqlite_factory(db), size=1)
    conn = pool()
    assert hasattr(conn, "cursor")
    assert hasattr(conn, "commit")
    assert hasattr(conn, "close")
    conn.close()


# ---------------------------------------------------------------------------
# Thread safety
# ---------------------------------------------------------------------------


def test_pool_thread_safety(tmp_path: Path) -> None:
    db = str(tmp_path / "t.db")
    # check_same_thread=False is required for cross-thread connection reuse.
    factory = lambda: sqlite3.connect(db, check_same_thread=False)  # noqa: E731
    pool = SimpleConnectionPool(factory, size=4)
    errors: list[Exception] = []

    def worker() -> None:
        try:
            with pool() as conn:
                cur = conn.cursor()
                cur.execute("SELECT 1")
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []


# ---------------------------------------------------------------------------
# pooled_sqlite_store integration
# ---------------------------------------------------------------------------


def test_pooled_sqlite_store_put_get(tmp_path: Path) -> None:
    from agent_recorder.adapters.system_clock import SystemClock
    from agent_recorder.adapters.ulid_id_gen import UlidIdGen
    from agent_recorder.domain.trace import Trace

    store = pooled_sqlite_store(str(tmp_path / "traces.db"), pool_size=2)
    clock = SystemClock()
    id_gen = UlidIdGen(clock)
    tid = id_gen.new_trace_id()
    trace = Trace(trace_id=tid, name="pool-test", started_at=clock.now_ns())
    store.put(trace)
    got = store.get(tid)
    assert got is not None
    assert got.trace_id == tid


# ---------------------------------------------------------------------------
# pooled_postgres_store dependency error
# ---------------------------------------------------------------------------


def test_pooled_postgres_store_dep_error() -> None:
    try:
        import psycopg as _  # noqa: F401
        pytest.skip("psycopg installed — DependencyError not raised")
    except ModuleNotFoundError:
        pass
    with pytest.raises(DependencyError, match="postgres"):
        pooled_postgres_store("postgresql://localhost/test")
