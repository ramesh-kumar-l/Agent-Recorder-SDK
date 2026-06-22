"""Tests for TenantRoutingStore (Phase 9)."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

import pytest

from agent_recorder.adapters.multi_tenant.routing_store import (
    TenantRoutingStore,
    make_default_activated_store,
    make_local_json_routing_store,
)
from agent_recorder.adapters.system_clock import SystemClock
from agent_recorder.adapters.ulid_id_gen import UlidIdGen
from agent_recorder.domain.trace import Trace

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_trace(name: str = "t") -> Trace:
    clock = SystemClock()
    tid = UlidIdGen(clock).new_trace_id()
    return Trace(trace_id=tid, name=name, started_at=clock.now_ns())


class _InMemStore:
    def __init__(self) -> None:
        self._data: dict[Any, Trace] = {}

    def put(self, trace: Trace) -> None:
        self._data[trace.trace_id] = trace

    def get(self, trace_id: Any) -> Trace | None:
        return self._data.get(trace_id)

    def list_ids(self) -> list[Any]:
        return list(self._data)

    def delete(self, trace_id: Any) -> None:
        self._data.pop(trace_id, None)


# ---------------------------------------------------------------------------
# validate_tenant_id
# ---------------------------------------------------------------------------


def test_valid_tenant_ids() -> None:
    from agent_recorder.domain.tenant import validate_tenant_id

    assert validate_tenant_id("tenant-1") == "tenant-1"
    assert validate_tenant_id("ACME") == "ACME"
    assert validate_tenant_id("a") == "a"


def test_invalid_tenant_ids() -> None:
    from agent_recorder.domain.tenant import validate_tenant_id

    with pytest.raises(ValueError, match="invalid tenant_id"):
        validate_tenant_id("-bad")
    with pytest.raises(ValueError, match="invalid tenant_id"):
        validate_tenant_id("")
    with pytest.raises(ValueError, match="invalid tenant_id"):
        validate_tenant_id("has space")


# ---------------------------------------------------------------------------
# TenantRoutingStore basic behaviour
# ---------------------------------------------------------------------------


def test_activate_creates_store_lazily() -> None:
    stores_created: list[str] = []

    def factory(tid: str) -> _InMemStore:
        stores_created.append(tid)
        return _InMemStore()

    routing = TenantRoutingStore(factory)
    assert stores_created == []
    routing.activate("acme")
    assert stores_created == ["acme"]
    routing.activate("acme")  # second activate reuses store
    assert stores_created == ["acme"]


def test_no_active_tenant_raises() -> None:
    routing = TenantRoutingStore(lambda _: _InMemStore())
    with pytest.raises(RuntimeError, match="no active tenant"):
        routing.list_ids()


def test_put_get_isolation() -> None:
    routing = TenantRoutingStore(lambda _: _InMemStore())
    routing.activate("alice")
    t1 = _make_trace("alice-trace")
    routing.put(t1)

    routing.activate("bob")
    t2 = _make_trace("bob-trace")
    routing.put(t2)

    routing.activate("alice")
    assert routing.get(t1.trace_id) is not None
    assert routing.get(t2.trace_id) is None  # bob's trace not visible to alice

    routing.activate("bob")
    assert routing.get(t1.trace_id) is None
    assert routing.get(t2.trace_id) is not None


def test_list_ids_scoped_to_tenant() -> None:
    routing = TenantRoutingStore(lambda _: _InMemStore())
    routing.activate("alice")
    routing.put(_make_trace())
    routing.put(_make_trace())

    routing.activate("bob")
    routing.put(_make_trace())

    routing.activate("alice")
    assert len(routing.list_ids()) == 2

    routing.activate("bob")
    assert len(routing.list_ids()) == 1


def test_delete_scoped_to_tenant() -> None:
    routing = TenantRoutingStore(lambda _: _InMemStore())
    routing.activate("alice")
    t = _make_trace()
    routing.put(t)
    routing.delete(t.trace_id)
    assert routing.get(t.trace_id) is None


def test_tenants_returns_all_known() -> None:
    routing = TenantRoutingStore(lambda _: _InMemStore())
    routing.activate("x")
    routing.activate("y")
    routing.activate("z")
    assert set(routing.tenants()) == {"x", "y", "z"}


# ---------------------------------------------------------------------------
# Thread safety
# ---------------------------------------------------------------------------


def test_concurrent_activate_different_tenants() -> None:
    created: list[str] = []
    lock = threading.Lock()

    def factory(tid: str) -> _InMemStore:
        with lock:
            created.append(tid)
        return _InMemStore()

    routing = TenantRoutingStore(factory)
    errors: list[Exception] = []

    def worker(tenant_id: str) -> None:
        try:
            routing.activate(tenant_id)
            routing.put(_make_trace())
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(f"t{i}",)) for i in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert len(routing.tenants()) == 8


# ---------------------------------------------------------------------------
# make_local_json_routing_store integration
# ---------------------------------------------------------------------------


def test_local_json_routing_store(tmp_path: Path) -> None:
    routing = make_local_json_routing_store(str(tmp_path))
    routing.activate("tenant-a")
    trace = _make_trace()
    routing.put(trace)
    assert routing.get(trace.trace_id) is not None
    assert (tmp_path / "tenants" / "tenant-a").is_dir()


def test_make_default_activated_store(tmp_path: Path) -> None:
    routing = make_default_activated_store(str(tmp_path))
    trace = _make_trace()
    routing.put(trace)
    assert routing.get(trace.trace_id) is not None
