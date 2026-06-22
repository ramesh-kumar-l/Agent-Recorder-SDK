"""FernetEncryptor: authenticated encryption at rest via the ``cryptography``
optional extra (``pip install agent-recorder[encryption]``).

Fernet is AES-128-CBC + HMAC-SHA256 with a timestamp — authenticated symmetric
encryption with a vetted construction (we never roll our own crypto). The
import is lazy so the core stays zero-dependency; a missing extra raises a clear
``DependencyError``. See adrs/0010-data-governance.md.
"""

from __future__ import annotations

from typing import Any

from agent_recorder.domain.errors import DependencyError, EncryptionError


class FernetEncryptor:
    """Symmetric encryptor backed by ``cryptography.fernet.Fernet``."""

    name = "fernet"

    def __init__(self, key: str | bytes) -> None:
        fernet_cls = _load_fernet()
        try:
            self._fernet: Any = fernet_cls(key)
        except Exception as exc:  # invalid key material
            raise EncryptionError(f"invalid Fernet key: {exc}") from exc

    def encrypt(self, plaintext: bytes) -> bytes:
        result: bytes = self._fernet.encrypt(plaintext)
        return result

    def decrypt(self, ciphertext: bytes) -> bytes:
        try:
            result: bytes = self._fernet.decrypt(ciphertext)
            return result
        except Exception as exc:  # tampered, wrong key, or corrupt
            raise EncryptionError(f"could not decrypt record: {exc}") from exc

    @staticmethod
    def generate_key() -> str:
        """Mint a new url-safe base64 key (for `agent-recorder` config)."""
        fernet_cls = _load_fernet()
        key: bytes = fernet_cls.generate_key()
        return key.decode("ascii")


def _load_fernet() -> Any:
    try:
        from cryptography.fernet import Fernet  # type: ignore[import-not-found]
    except ModuleNotFoundError as exc:
        raise DependencyError(
            "encryption requires the 'cryptography' extra: "
            "pip install agent-recorder[encryption]"
        ) from exc
    return Fernet
