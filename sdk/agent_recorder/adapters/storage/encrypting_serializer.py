"""EncryptingSerializer: transparent encryption at rest (Phase 7).

A decorator over any ``Serializer``: it serializes a trace with the inner codec,
then encrypts the bytes (and reverses on read). Because every store writes
through a ``Serializer``, wrapping it here gives encryption at rest for the
local *and* SQL stores with no store changes. See adrs/0010-data-governance.md.
"""

from __future__ import annotations

from agent_recorder.domain.trace import Trace
from agent_recorder.ports.encryptor import Encryptor
from agent_recorder.ports.serializer import Serializer


class EncryptingSerializer:
    """Wrap an inner serializer so persisted bytes are encrypted."""

    def __init__(self, inner: Serializer, encryptor: Encryptor) -> None:
        self._inner = inner
        self._encryptor = encryptor

    def to_bytes(self, trace: Trace) -> bytes:
        return self._encryptor.encrypt(self._inner.to_bytes(trace))

    def from_bytes(self, data: bytes) -> Trace:
        return self._inner.from_bytes(self._encryptor.decrypt(data))
