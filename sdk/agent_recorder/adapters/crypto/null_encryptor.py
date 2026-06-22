"""NullEncryptor: the zero-dependency default (no encryption at rest).

Identity transform so the storage path is uniform whether or not encryption is
configured. Selecting real encryption swaps in ``FernetEncryptor``.
See adrs/0010-data-governance.md.
"""

from __future__ import annotations


class NullEncryptor:
    """Pass-through encryptor. Bytes are stored as-is."""

    name = "null"

    def encrypt(self, plaintext: bytes) -> bytes:
        return plaintext

    def decrypt(self, ciphertext: bytes) -> bytes:
        return ciphertext
