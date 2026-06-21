"""Storage ports.

``TraceStore`` persists whole traces; ``BlobStore`` is a content-addressed
store for large payloads referenced from spans. The domain never knows which
backend is in use. See project-memory-bank/09-storage-model.md.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.trace import Trace


@runtime_checkable
class TraceStore(Protocol):
    """Append-only persistence for sealed traces."""

    def put(self, trace: Trace) -> None: ...

    def get(self, trace_id: TraceId) -> Trace | None: ...

    def list_ids(self) -> list[TraceId]:
        """Return trace ids, newest first (ULID order, reversed)."""
        ...

    def delete(self, trace_id: TraceId) -> bool:
        """Remove a trace. Returns True if something was deleted."""
        ...


@runtime_checkable
class BlobStore(Protocol):
    """Content-addressed blob storage. Key is ``sha256(content)`` hex."""

    def put(self, content: bytes) -> str: ...

    def get(self, ref: str) -> bytes | None: ...

    def exists(self, ref: str) -> bool: ...
