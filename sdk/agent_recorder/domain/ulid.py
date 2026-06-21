"""Pure ULID encoding (Crockford base32).

ULID = 48-bit millisecond timestamp + 80-bit randomness, rendered as 26
lexicographically-sortable characters. Sorting a list of ULIDs orders them by
creation time, which we rely on for stable span/trace ordering.

This module is pure: it encodes integers a caller supplies. Time and randomness
come from the ``Clock`` and ``IdGen`` ports (see adapters/ulid_id_gen.py), which
keeps generation testable and deterministic. See adrs/0002-ulid-identifiers.md.
"""

from __future__ import annotations

# Crockford base32: excludes I, L, O, U to avoid ambiguity.
_ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
_DECODE = {c: i for i, c in enumerate(_ALPHABET)}

_TIME_LEN = 10  # 48 bits -> 10 base32 chars
_RAND_LEN = 16  # 80 bits -> 16 base32 chars
ULID_LEN = _TIME_LEN + _RAND_LEN  # 26

MAX_TIME = (1 << 48) - 1
MAX_RANDOM = (1 << 80) - 1


def _encode(value: int, length: int) -> str:
    chars = []
    for _ in range(length):
        chars.append(_ALPHABET[value & 0x1F])
        value >>= 5
    return "".join(reversed(chars))


def encode(time_ms: int, randomness: int) -> str:
    """Encode a millisecond timestamp and 80-bit randomness into a ULID."""
    if not 0 <= time_ms <= MAX_TIME:
        raise ValueError(f"time_ms out of range: {time_ms}")
    if not 0 <= randomness <= MAX_RANDOM:
        raise ValueError(f"randomness out of range: {randomness}")
    return _encode(time_ms, _TIME_LEN) + _encode(randomness, _RAND_LEN)


def decode_time(ulid: str) -> int:
    """Extract the millisecond timestamp from a ULID (used in tests/tooling)."""
    if len(ulid) != ULID_LEN:
        raise ValueError(f"invalid ULID length: {ulid!r}")
    value = 0
    for ch in ulid[:_TIME_LEN]:
        value = (value << 5) | _decode_char(ch)
    return value


def is_valid(ulid: str) -> bool:
    """Return True if ``ulid`` is a syntactically valid 26-char ULID."""
    if not isinstance(ulid, str) or len(ulid) != ULID_LEN:
        return False
    return all(ch in _DECODE for ch in ulid.upper())


def _decode_char(ch: str) -> int:
    try:
        return _DECODE[ch.upper()]
    except KeyError as exc:  # pragma: no cover - defensive
        raise ValueError(f"invalid ULID character: {ch!r}") from exc
