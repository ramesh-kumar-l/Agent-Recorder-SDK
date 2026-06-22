"""SqlTraceStore: a TraceStore over any DB-API 2.0 connection (Phase 7).

One row per trace ``(trace_id PRIMARY KEY, doc <blob>)`` where ``doc`` is the
serialized (optionally encrypted) trace. The same code runs on sqlite (stdlib,
fully tested) and Postgres (``[postgres]`` extra) — only the :class:`Dialect`
differs. A fresh connection is opened per operation, which is correct under the
threaded API server; connection pooling is a documented future optimization.
See project-memory-bank/09-storage-model.md and adrs/0009-enterprise-rbac.md.
"""

from __future__ import annotations

from collections.abc import Callable
from contextlib import closing
from typing import Any

from agent_recorder.adapters.json_serializer import JsonSerializer
from agent_recorder.adapters.storage.sql_dialect import POSTGRES, SQLITE, Dialect
from agent_recorder.domain.errors import DependencyError, StorageError
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.trace import Trace
from agent_recorder.domain.ulid import is_valid
from agent_recorder.ports.serializer import Serializer

Connect = Callable[[], Any]


class SqlTraceStore:
    """DB-API 2.0 backed TraceStore (sqlite or Postgres via a Dialect)."""

    def __init__(
        self,
        connect: Connect,
        *,
        dialect: Dialect,
        serializer: Serializer | None = None,
        table: str = "agent_traces",
    ) -> None:
        self._connect = connect
        self._d = dialect
        self._serializer = serializer or JsonSerializer()
        self._table = table
        self._ensure_schema()

    def _ensure_schema(self) -> None:
        ddl = (
            f"CREATE TABLE IF NOT EXISTS {self._table} ("
            f"trace_id TEXT PRIMARY KEY, doc {self._d.blob_type} NOT NULL)"
        )
        self._execute(ddl, (), commit=True)

    def put(self, trace: Trace) -> None:
        doc = self._serializer.to_bytes(trace)
        ph = self._d.placeholder
        sql = (
            f"INSERT INTO {self._table} (trace_id, doc) VALUES ({ph}, {ph}) "
            "ON CONFLICT (trace_id) DO UPDATE SET doc = EXCLUDED.doc"
        )
        self._execute(sql, (str(trace.trace_id), doc), commit=True)

    def get(self, trace_id: TraceId) -> Trace | None:
        ph = self._d.placeholder
        row = self._query_one(
            f"SELECT doc FROM {self._table} WHERE trace_id = {ph}", (str(trace_id),)
        )
        if row is None:
            return None
        return self._serializer.from_bytes(bytes(row[0]))

    def list_ids(self) -> list[TraceId]:
        rows = self._query_all(
            f"SELECT trace_id FROM {self._table} ORDER BY trace_id DESC", ()
        )
        return [TraceId(r[0]) for r in rows if is_valid(r[0])]

    def delete(self, trace_id: TraceId) -> bool:
        ph = self._d.placeholder
        count = self._execute(
            f"DELETE FROM {self._table} WHERE trace_id = {ph}",
            (str(trace_id),),
            commit=True,
        )
        return count > 0

    # -- DB-API plumbing ----------------------------------------------------

    def _execute(self, sql: str, params: tuple[Any, ...], *, commit: bool) -> int:
        try:
            with closing(self._connect()) as conn, closing(conn.cursor()) as cur:
                cur.execute(sql, params)
                affected = cur.rowcount
                if commit:
                    conn.commit()
                return int(affected)
        except Exception as exc:  # surface as a typed storage failure
            raise StorageError(f"sql store operation failed: {exc}") from exc

    def _query_one(self, sql: str, params: tuple[Any, ...]) -> tuple[Any, ...] | None:
        try:
            with closing(self._connect()) as conn, closing(conn.cursor()) as cur:
                cur.execute(sql, params)
                row = cur.fetchone()
                return None if row is None else tuple(row)
        except Exception as exc:
            raise StorageError(f"sql store query failed: {exc}") from exc

    def _query_all(self, sql: str, params: tuple[Any, ...]) -> list[tuple[Any, ...]]:
        try:
            with closing(self._connect()) as conn, closing(conn.cursor()) as cur:
                cur.execute(sql, params)
                return [tuple(r) for r in cur.fetchall()]
        except Exception as exc:
            raise StorageError(f"sql store query failed: {exc}") from exc


def sqlite_store(path: str, *, serializer: Serializer | None = None) -> SqlTraceStore:
    """Build a SqlTraceStore over a local sqlite file (stdlib, zero-dep)."""
    import sqlite3

    def _connect() -> Any:
        return sqlite3.connect(path)

    return SqlTraceStore(_connect, dialect=SQLITE, serializer=serializer)


def postgres_store(dsn: str, *, serializer: Serializer | None = None) -> SqlTraceStore:
    """Build a SqlTraceStore over Postgres (requires the ``[postgres]`` extra)."""
    try:
        import psycopg  # type: ignore[import-not-found]
    except ModuleNotFoundError as exc:
        raise DependencyError(
            "the postgres store requires the 'postgres' extra: "
            "pip install agent-recorder[postgres]"
        ) from exc

    def _connect() -> Any:
        return psycopg.connect(dsn)

    return SqlTraceStore(_connect, dialect=POSTGRES, serializer=serializer)
