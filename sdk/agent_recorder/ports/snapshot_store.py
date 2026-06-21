"""Snapshot storage port.

``SnapshotStore`` persists immutable context snapshots, mirroring ``TraceStore``.
The domain never knows which backend is in use. Snapshot ids are ULIDs (reusing
``TraceId``) so a reverse-sorted listing is newest-first.
See project-memory-bank/09-storage-model.md.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.snapshot import Snapshot


@runtime_checkable
class SnapshotStore(Protocol):
    """Append-only persistence for context snapshots."""

    def put(self, snapshot: Snapshot) -> None: ...

    def get(self, snapshot_id: TraceId) -> Snapshot | None: ...

    def list_ids(self) -> list[TraceId]:
        """Return snapshot ids, newest first (ULID order, reversed)."""
        ...

    def delete(self, snapshot_id: TraceId) -> bool:
        """Remove a snapshot. Returns True if something was deleted."""
        ...
