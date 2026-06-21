"""SCP integration ports — the trust boundary to the Semantic Control Plane.

Agent Recorder owns observability/replayability; SCP owns knowledge, trust,
retrieval and governance. We NEVER reimplement those. These read-only ports let
us reference and (later) enrich, never mutate, SCP state. Default adapters are
stubs/no-ops so recording works with no live SCP.
See project-memory-bank/11-trust-boundaries.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable


@dataclass(frozen=True, slots=True)
class MemoryDescriptor:
    """Lightweight description of an SCP memory, resolved by reference."""

    memory_id: str
    version: str
    summary: str | None = None
    attributes: dict[str, Any] | None = None


@runtime_checkable
class ScpMemoryPort(Protocol):
    """Resolve a memory reference (id + version) to a descriptor. Read-only."""

    def resolve(self, memory_id: str, version: str) -> MemoryDescriptor | None: ...


@runtime_checkable
class ScpTrustPort(Protocol):
    """Fetch a trust score in [0, 1] for an entity, if SCP knows it."""

    def trust_score(self, entity_id: str) -> float | None: ...


@runtime_checkable
class ScpQueryPort(Protocol):
    """Semantic similarity, used by diff/RCA in later phases. Never our own."""

    def similar(self, text: str, k: int = 5) -> list[tuple[str, float]]: ...
