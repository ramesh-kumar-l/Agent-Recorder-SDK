"""Stub SCP adapters: record references without a live SCP.

These satisfy the SCP ports while doing nothing, so recording always succeeds
when no SCP endpoint is configured (ports fail safe). Real adapters bind when an
SCP endpoint is provided in a later phase.
See project-memory-bank/11-trust-boundaries.md.
"""

from __future__ import annotations

from agent_recorder.ports.scp import MemoryDescriptor


class StubScpMemory:
    """No-op memory resolver. Returns None — the ref is still stored on the span."""

    def resolve(self, memory_id: str, version: str) -> MemoryDescriptor | None:
        return None


class StubScpTrust:
    """No-op trust source. Returns None — no enrichment without a live SCP."""

    def trust_score(self, entity_id: str) -> float | None:
        return None


class StubScpQuery:
    """No-op semantic query. Returns no matches."""

    def similar(self, text: str, k: int = 5) -> list[tuple[str, float]]:
        return []
