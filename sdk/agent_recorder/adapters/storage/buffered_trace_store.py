"""BufferedTraceStore: async write path via a ThreadPoolExecutor (Phase 8).

Puts go to a background thread pool; reads (get / list_ids / delete) are
always synchronous because callers need the result immediately.

Lifecycle:
- ``flush(timeout)`` — wait for all queued puts to complete.
- ``close()``        — flush then shut down the executor.

The host is responsible for calling ``close()`` at shutdown (or using the store
as a context manager). The Recorder composition root wires this up automatically
when ``write_buffer_workers > 0``.

See adrs/0011-performance-scale.md.
"""

from __future__ import annotations

import threading
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any

from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.trace import Trace
from agent_recorder.ports.store import TraceStore


class BufferedTraceStore:
    """Wraps any TraceStore, submitting put() calls to a background thread pool.

    Implements the TraceStore protocol — a drop-in replacement.
    """

    def __init__(self, store: TraceStore, *, max_workers: int = 2) -> None:
        if max_workers < 1:
            raise ValueError("max_workers must be >= 1")
        self._store = store
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="ar-write")
        self._futures: list[Future[None]] = []
        self._lock = threading.Lock()

    # -- write path (async) ------------------------------------------------

    def put(self, trace: Trace) -> None:
        """Submit the put to the background executor and return immediately."""
        f: Future[None] = self._executor.submit(self._store.put, trace)
        with self._lock:
            # Prune already-done futures to avoid unbounded growth.
            self._futures = [p for p in self._futures if not p.done()]
            self._futures.append(f)

    # -- read path (synchronous) -------------------------------------------

    def get(self, trace_id: TraceId) -> Trace | None:
        return self._store.get(trace_id)

    def list_ids(self) -> list[TraceId]:
        return self._store.list_ids()

    def delete(self, trace_id: TraceId) -> bool:
        return self._store.delete(trace_id)

    # -- lifecycle ---------------------------------------------------------

    def flush(self, timeout: float = 30.0) -> None:
        """Block until all pending puts have completed (or timeout)."""
        with self._lock:
            pending = list(self._futures)
            self._futures.clear()
        for f in pending:
            f.result(timeout=timeout)

    def close(self) -> None:
        """Flush pending writes then shut down the executor."""
        self.flush()
        self._executor.shutdown(wait=True)

    # -- context manager ---------------------------------------------------

    def __enter__(self) -> BufferedTraceStore:
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()
