"""LocalSnapshotStore: the default, zero-config snapshot store.

One file per snapshot at ``<root>/snapshots/<snapshot_id>.json``. Writes are
atomic (temp file + ``os.replace``) so a crash mid-write never leaves a partial
snapshot. ULID filenames mean a reverse-sorted listing is newest-first. Mirrors
``LocalJSONStore``. See project-memory-bank/09-storage-model.md.
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path

from agent_recorder.domain.errors import StorageError
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.snapshot import Snapshot
from agent_recorder.domain.ulid import is_valid
from agent_recorder.serialization.json_codec import pretty_bytes
from agent_recorder.serialization.snapshot_codec import (
    snapshot_from_dict,
    snapshot_to_dict,
)


class LocalSnapshotStore:
    """Filesystem-backed SnapshotStore writing one JSON file per snapshot."""

    def __init__(self, root: str | os.PathLike[str] = ".agent-recorder") -> None:
        self._root = Path(root)
        self._dir = self._root / "snapshots"
        self._lock = threading.Lock()

    def _path(self, snapshot_id: TraceId) -> Path:
        return self._dir / f"{snapshot_id}.json"

    def put(self, snapshot: Snapshot) -> None:
        data = pretty_bytes(snapshot_to_dict(snapshot))
        try:
            with self._lock:
                self._dir.mkdir(parents=True, exist_ok=True)
                self._atomic_write(self._path(snapshot.snapshot_id), data)
        except OSError as exc:
            raise StorageError(
                f"failed to write snapshot {snapshot.snapshot_id}: {exc}"
            ) from exc

    def get(self, snapshot_id: TraceId) -> Snapshot | None:
        path = self._path(snapshot_id)
        if not path.exists():
            return None
        try:
            return snapshot_from_dict(json.loads(path.read_bytes()))
        except OSError as exc:
            raise StorageError(
                f"failed to read snapshot {snapshot_id}: {exc}"
            ) from exc

    def list_ids(self) -> list[TraceId]:
        if not self._dir.exists():
            return []
        ids = [
            TraceId(p.stem) for p in self._dir.glob("*.json") if is_valid(p.stem)
        ]
        ids.sort(reverse=True)  # ULID order -> newest first
        return ids

    def delete(self, snapshot_id: TraceId) -> bool:
        path = self._path(snapshot_id)
        try:
            with self._lock:
                if path.exists():
                    path.unlink()
                    return True
                return False
        except OSError as exc:
            raise StorageError(
                f"failed to delete snapshot {snapshot_id}: {exc}"
            ) from exc

    @staticmethod
    def _atomic_write(path: Path, data: bytes) -> None:
        fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(tmp, path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
