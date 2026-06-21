"""LocalJSONStore: the default, zero-config trace store.

One file per trace at ``<root>/traces/<trace_id>.json``. Writes are atomic
(temp file + ``os.replace``) so a crash mid-write never leaves a partial trace.
ULID filenames mean a reverse-sorted directory listing is newest-first.
See project-memory-bank/09-storage-model.md and adrs/0003-default-local-store.md.
"""

from __future__ import annotations

import os
import tempfile
import threading
from pathlib import Path

from agent_recorder.adapters.json_serializer import JsonSerializer
from agent_recorder.domain.errors import StorageError
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.trace import Trace
from agent_recorder.domain.ulid import is_valid
from agent_recorder.ports.serializer import Serializer


class LocalJSONStore:
    """Filesystem-backed TraceStore writing one JSON file per trace."""

    def __init__(
        self, root: str | os.PathLike[str] = ".agent-recorder", *,
        serializer: Serializer | None = None,
    ) -> None:
        self._root = Path(root)
        self._dir = self._root / "traces"
        self._serializer = serializer or JsonSerializer()
        self._lock = threading.Lock()

    def _path(self, trace_id: TraceId) -> Path:
        return self._dir / f"{trace_id}.json"

    def put(self, trace: Trace) -> None:
        data = self._serializer.to_bytes(trace)
        try:
            with self._lock:
                self._dir.mkdir(parents=True, exist_ok=True)
                self._atomic_write(self._path(trace.trace_id), data)
        except OSError as exc:
            raise StorageError(f"failed to write trace {trace.trace_id}: {exc}") from exc

    def get(self, trace_id: TraceId) -> Trace | None:
        path = self._path(trace_id)
        if not path.exists():
            return None
        try:
            return self._serializer.from_bytes(path.read_bytes())
        except OSError as exc:
            raise StorageError(f"failed to read trace {trace_id}: {exc}") from exc

    def list_ids(self) -> list[TraceId]:
        if not self._dir.exists():
            return []
        ids = [
            TraceId(p.stem)
            for p in self._dir.glob("*.json")
            if is_valid(p.stem)
        ]
        ids.sort(reverse=True)  # ULID order -> newest first
        return ids

    def delete(self, trace_id: TraceId) -> bool:
        path = self._path(trace_id)
        try:
            with self._lock:
                if path.exists():
                    path.unlink()
                    return True
                return False
        except OSError as exc:
            raise StorageError(f"failed to delete trace {trace_id}: {exc}") from exc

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
