"""SimpleConnectionPool: thread-safe DB-API 2.0 connection pool (Phase 8).

Wraps any ``Connect = Callable[[], Any]`` factory with a ``queue.Queue`` pool.
The pool itself is callable, so it can be passed directly as the ``connect``
argument to ``SqlTraceStore`` without changing the store at all.

A ``_PooledConnection`` proxy overrides ``close()`` to return the raw connection
to the pool rather than destroying it, making the lifecycle transparent to
``SqlTraceStore._execute`` which uses ``contextlib.closing``.

See adrs/0011-performance-scale.md.
"""

from __future__ import annotations

import contextlib
import queue
from typing import Any

from agent_recorder.adapters.storage.sql_dialect import POSTGRES, SQLITE
from agent_recorder.adapters.storage.sql_trace_store import SqlTraceStore
from agent_recorder.domain.errors import DependencyError
from agent_recorder.ports.serializer import Serializer

Connect = Any  # Callable[[], DB-API 2.0 connection]

_POOL_TIMEOUT = 30.0  # seconds to wait for an available connection


class _PooledConnection:
    """Proxy that returns the raw connection to its pool on close()."""

    __slots__ = ("_raw", "_pool")

    def __init__(self, raw: Any, pool: SimpleConnectionPool) -> None:
        self._raw = raw
        self._pool = pool

    def cursor(self) -> Any:
        return self._raw.cursor()

    def commit(self) -> None:
        self._raw.commit()

    def rollback(self) -> None:
        self._raw.rollback()

    def close(self) -> None:
        self._pool._return(self._raw)

    def __enter__(self) -> _PooledConnection:
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()


class SimpleConnectionPool:
    """Thread-safe fixed-size pool of DB-API 2.0 connections.

    The pool is callable (implements ``Connect``) so it can be passed directly
    to ``SqlTraceStore(connect=pool, ...)``.
    """

    def __init__(self, factory: Any, *, size: int = 4) -> None:
        if size < 1:
            raise ValueError("pool size must be >= 1")
        self._factory = factory
        self._pool: queue.Queue[Any] = queue.Queue(maxsize=size)
        for _ in range(size):
            self._pool.put(factory())

    def __call__(self) -> _PooledConnection:
        """Acquire a connection (blocks up to _POOL_TIMEOUT seconds)."""
        try:
            raw = self._pool.get(timeout=_POOL_TIMEOUT)
        except queue.Empty as exc:
            raise TimeoutError("connection pool exhausted") from exc
        return _PooledConnection(raw, self)

    def _return(self, raw: Any) -> None:
        try:
            self._pool.put_nowait(raw)
        except queue.Full:
            with contextlib.suppress(Exception):
                raw.close()

    def close(self) -> None:
        """Close all idle connections in the pool."""
        while True:
            try:
                conn = self._pool.get_nowait()
                with contextlib.suppress(Exception):
                    conn.close()
            except queue.Empty:
                break


def pooled_sqlite_store(
    path: str, *, pool_size: int = 4, serializer: Serializer | None = None
) -> SqlTraceStore:
    """SqlTraceStore over sqlite with a connection pool (stdlib, zero-dep).

    ``check_same_thread=False`` is required because pooled connections are
    created once and reused across different worker threads.
    """
    import sqlite3

    pool = SimpleConnectionPool(
        lambda: sqlite3.connect(path, check_same_thread=False), size=pool_size
    )
    return SqlTraceStore(pool, dialect=SQLITE, serializer=serializer)


def pooled_postgres_store(
    dsn: str, *, pool_size: int = 4, serializer: Serializer | None = None
) -> SqlTraceStore:
    """SqlTraceStore over Postgres with a connection pool (requires ``[postgres]``)."""
    try:
        import psycopg  # type: ignore[import-not-found]
    except ModuleNotFoundError as exc:
        raise DependencyError(
            "the postgres store requires the 'postgres' extra: "
            "pip install agent-recorder[postgres]"
        ) from exc

    pool = SimpleConnectionPool(lambda: psycopg.connect(dsn), size=pool_size)
    return SqlTraceStore(pool, dialect=POSTGRES, serializer=serializer)
