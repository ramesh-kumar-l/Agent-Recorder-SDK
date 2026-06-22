"""TenantRoutingStore: thread-local per-tenant TraceStore routing (Phase 9).

Routes each request thread's TraceStore operations to an isolated per-tenant store.
The active tenant is set per-thread before each request via ``activate(tenant_id)``.
Per-tenant stores are created lazily by a caller-supplied factory and cached for
the process lifetime. See adrs/0012-multi-tenant-saas.md.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from typing import Any

from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.tenant import DEFAULT_TENANT, validate_tenant_id
from agent_recorder.domain.trace import Trace


class TenantRoutingStore:
    """TraceStore that routes each thread's operations to a per-tenant store.

    Usage in the HTTP server::

        routing_store.activate(tenant_id)  # once per request, before dispatch
        store.get(trace_id)                # transparently hits the tenant's store
    """

    def __init__(self, factory: Callable[[str], Any]) -> None:
        """
        Args:
            factory: Called with tenant_id to build a new TraceStore. Called
                     at most once per tenant under a lock (double-checked).
        """
        self._factory = factory
        self._stores: dict[str, Any] = {}
        self._stores_lock = threading.Lock()
        self._local: threading.local = threading.local()

    def activate(self, tenant_id: str) -> None:
        """Set the active tenant for the current thread, creating its store if needed."""
        validate_tenant_id(tenant_id)
        if tenant_id not in self._stores:
            with self._stores_lock:
                if tenant_id not in self._stores:
                    self._stores[tenant_id] = self._factory(tenant_id)
        self._local.tenant_id = tenant_id

    def _active_store(self) -> Any:
        tenant_id: str | None = getattr(self._local, "tenant_id", None)
        if tenant_id is None:
            raise RuntimeError(
                "no active tenant on this thread — call activate(tenant_id) before use"
            )
        return self._stores[tenant_id]

    def put(self, trace: Trace) -> None:
        self._active_store().put(trace)

    def get(self, trace_id: TraceId) -> Trace | None:
        return self._active_store().get(trace_id)  # type: ignore[no-any-return]

    def list_ids(self) -> list[TraceId]:
        return self._active_store().list_ids()  # type: ignore[no-any-return]

    def delete(self, trace_id: TraceId) -> None:
        self._active_store().delete(trace_id)

    def tenants(self) -> list[str]:
        """Return all tenant IDs with active stores (in creation order)."""
        with self._stores_lock:
            return list(self._stores)


def make_local_json_routing_store(base_path: str) -> TenantRoutingStore:
    """Build a TenantRoutingStore backed by per-tenant LocalJSONStores.

    Each tenant's traces are isolated in ``{base_path}/tenants/{tenant_id}/``.
    """
    from agent_recorder.adapters.storage.local_json_store import LocalJSONStore

    def factory(tenant_id: str) -> LocalJSONStore:
        import os

        tenant_path = os.path.join(base_path, "tenants", tenant_id)
        return LocalJSONStore(tenant_path)

    return TenantRoutingStore(factory)


def make_default_activated_store(base_path: str) -> TenantRoutingStore:
    """Build a routing store pre-activated with DEFAULT_TENANT for single-tenant use."""
    store = make_local_json_routing_store(base_path)
    store.activate(DEFAULT_TENANT)
    return store
