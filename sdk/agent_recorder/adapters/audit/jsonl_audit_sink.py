"""JsonlAuditSink: append-only audit log on the local filesystem (Phase 7).

One JSON object per line at ``<root>/audit/audit.jsonl``. Append-only is the
tamper-resistance primitive; a future ADR may add hash-chaining. Reads return
newest-first. Concurrent appends from the threaded API server are serialized by
a lock. See adrs/0010-data-governance.md.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path

from agent_recorder.domain.audit import AuditEvent
from agent_recorder.domain.errors import StorageError
from agent_recorder.serialization.audit_codec import audit_from_dict, audit_to_dict


class JsonlAuditSink:
    """Filesystem-backed AuditSink writing append-only JSON lines."""

    def __init__(self, root: str = ".agent-recorder") -> None:
        self._path = Path(root) / "audit" / "audit.jsonl"
        self._lock = threading.Lock()

    def record(self, event: AuditEvent) -> None:
        line = json.dumps(audit_to_dict(event), ensure_ascii=False)
        try:
            with self._lock:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                with self._path.open("a", encoding="utf-8") as fh:
                    fh.write(line + "\n")
        except OSError as exc:
            raise StorageError(f"failed to append audit event: {exc}") from exc

    def read(self, limit: int | None = None) -> list[AuditEvent]:
        if not self._path.exists():
            return []
        try:
            raw = self._path.read_text(encoding="utf-8")
        except OSError as exc:
            raise StorageError(f"failed to read audit log: {exc}") from exc
        events = [
            audit_from_dict(json.loads(line))
            for line in raw.splitlines()
            if line.strip()
        ]
        events.reverse()  # newest first
        return events if limit is None else events[:limit]
