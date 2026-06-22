"""Encryption port (Phase 7).

An ``Encryptor`` transforms record bytes for storage at rest. The default is a
no-op (``NullEncryptor``); the ``fernet`` adapter provides real authenticated
encryption via the optional ``cryptography`` extra. The encryptor wraps the
serializer, so it composes with any store. See adrs/0010-data-governance.md.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class Encryptor(Protocol):
    """Symmetric encrypt/decrypt of opaque record bytes."""

    name: str

    def encrypt(self, plaintext: bytes) -> bytes: ...

    def decrypt(self, ciphertext: bytes) -> bytes: ...
