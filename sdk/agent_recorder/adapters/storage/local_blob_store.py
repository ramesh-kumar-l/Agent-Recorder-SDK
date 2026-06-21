"""LocalBlobStore: content-addressed storage for large payloads.

Key = ``sha256(content)`` hex, so identical payloads dedup naturally. Phase 1
ships this primitive (and tests it) for the reference-not-inline design; the
default record path inlines small payloads for single-file portability and opts
into offloading explicitly. See project-memory-bank/09-storage-model.md.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
import threading
from pathlib import Path

from agent_recorder.domain.errors import StorageError


class LocalBlobStore:
    """Filesystem-backed BlobStore under ``<root>/blobs/<sha256>``."""

    def __init__(self, root: str | os.PathLike[str] = ".agent-recorder") -> None:
        self._dir = Path(root) / "blobs"
        self._lock = threading.Lock()

    def put(self, content: bytes) -> str:
        ref = hashlib.sha256(content).hexdigest()
        path = self._dir / ref
        try:
            with self._lock:
                self._dir.mkdir(parents=True, exist_ok=True)
                if not path.exists():  # content-addressed: write once
                    self._atomic_write(path, content)
        except OSError as exc:
            raise StorageError(f"failed to write blob {ref}: {exc}") from exc
        return ref

    def get(self, ref: str) -> bytes | None:
        path = self._dir / ref
        if not path.exists():
            return None
        try:
            return path.read_bytes()
        except OSError as exc:
            raise StorageError(f"failed to read blob {ref}: {exc}") from exc

    def exists(self, ref: str) -> bool:
        return (self._dir / ref).exists()

    @staticmethod
    def _atomic_write(path: Path, data: bytes) -> None:
        fd, tmp = tempfile.mkstemp(dir=str(path.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
            os.replace(tmp, path)
        except BaseException:
            Path(tmp).unlink(missing_ok=True)
            raise
