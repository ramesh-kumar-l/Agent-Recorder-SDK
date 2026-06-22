"""Tests for BufferedTraceStore (Phase 8 async write path)."""

from __future__ import annotations

import threading
import time

import pytest

from agent_recorder.adapters.storage.buffered_trace_store import BufferedTraceStore
from agent_recorder.adapters.system_clock import SystemClock
from agent_recorder.adapters.ulid_id_gen import UlidIdGen
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.trace import Trace
from agent_recorder.ports.store import TraceStore

# ---------------------------------------------------------------------------
# In-memory fake store for deterministic testing
# ---------------------------------------------------------------------------


class _MemStore:
    """Minimal in-memory TraceStore with an optional write delay."""

    def __init__(self, *, delay: float = 0.0) -> None:
        self._data: dict[str, Trace] = {}
        self._delay = delay
        self.put_count = 0
        self._lock = threading.Lock()

    def put(self, trace: Trace) -> None:
        if self._delay:
            time.sleep(self._delay)
        with self._lock:
            self._data[str(trace.trace_id)] = trace
            self.put_count += 1

    def get(self, trace_id: TraceId) -> Trace | None:
        return self._data.get(str(trace_id))

    def list_ids(self) -> list[TraceId]:
        return [TraceId(k) for k in self._data]

    def delete(self, trace_id: TraceId) -> bool:
        return self._data.pop(str(trace_id), None) is not None


assert isinstance(_MemStore(), TraceStore)


def _trace(name: str = "t") -> Trace:
    clock = SystemClock()
    tid = UlidIdGen(clock).new_trace_id()
    return Trace(trace_id=tid, name=name, started_at=clock.now_ns())


# ---------------------------------------------------------------------------
# Basic put / read
# ---------------------------------------------------------------------------


def test_buffered_put_is_visible_after_flush() -> None:
    inner = _MemStore()
    buf = BufferedTraceStore(inner, max_workers=1)
    t = _trace()
    buf.put(t)
    buf.flush()
    assert inner.get(t.trace_id) is not None


def test_buffered_get_reads_from_inner() -> None:
    inner = _MemStore()
    buf = BufferedTraceStore(inner, max_workers=1)
    t = _trace()
    inner.put(t)  # direct put bypasses buffer
    assert buf.get(t.trace_id) is not None


def test_buffered_list_ids_delegates() -> None:
    inner = _MemStore()
    buf = BufferedTraceStore(inner, max_workers=1)
    t = _trace()
    inner.put(t)
    assert t.trace_id in buf.list_ids()


def test_buffered_delete_delegates() -> None:
    inner = _MemStore()
    buf = BufferedTraceStore(inner, max_workers=1)
    t = _trace()
    inner.put(t)
    assert buf.delete(t.trace_id) is True
    assert buf.get(t.trace_id) is None


# ---------------------------------------------------------------------------
# Async behaviour
# ---------------------------------------------------------------------------


def test_put_returns_before_write_completes() -> None:
    """put() should return immediately even when the store is slow."""
    inner = _MemStore(delay=0.05)
    buf = BufferedTraceStore(inner, max_workers=1)
    t = _trace()
    start = time.monotonic()
    buf.put(t)
    elapsed = time.monotonic() - start
    # put() itself should return well under the store's 50ms delay
    assert elapsed < 0.04
    buf.flush()
    assert inner.put_count == 1


def test_flush_waits_for_all_puts() -> None:
    inner = _MemStore(delay=0.01)
    buf = BufferedTraceStore(inner, max_workers=2)
    traces = [_trace(f"t{i}") for i in range(6)]
    for t in traces:
        buf.put(t)
    buf.flush()
    assert inner.put_count == 6


def test_multiple_flushes_are_idempotent() -> None:
    inner = _MemStore()
    buf = BufferedTraceStore(inner, max_workers=1)
    t = _trace()
    buf.put(t)
    buf.flush()
    buf.flush()  # second flush on empty queue must not raise
    assert inner.put_count == 1


# ---------------------------------------------------------------------------
# Context manager
# ---------------------------------------------------------------------------


def test_context_manager_calls_close() -> None:
    inner = _MemStore()
    with BufferedTraceStore(inner, max_workers=1) as buf:
        buf.put(_trace())
    # After __exit__, executor is shut down; inner has the trace.
    assert inner.put_count == 1


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------


def test_max_workers_must_be_positive() -> None:
    inner = _MemStore()
    with pytest.raises(ValueError, match=">= 1"):
        BufferedTraceStore(inner, max_workers=0)
