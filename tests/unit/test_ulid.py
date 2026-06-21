"""ULID encoding: length, charset, sortability, round-trip of the time field."""

from __future__ import annotations

import pytest

from agent_recorder.domain.ulid import (
    MAX_RANDOM,
    MAX_TIME,
    ULID_LEN,
    decode_time,
    encode,
    is_valid,
)


def test_encode_length_and_charset() -> None:
    ulid = encode(1_700_000_000_000, 12345)
    assert len(ulid) == ULID_LEN == 26
    assert is_valid(ulid)
    assert "I" not in ulid and "L" not in ulid and "O" not in ulid and "U" not in ulid


def test_time_field_round_trips() -> None:
    for ms in (0, 1, 1_700_000_000_000, MAX_TIME):
        assert decode_time(encode(ms, 0)) == ms


def test_lexicographic_order_matches_time_order() -> None:
    earlier = encode(1_000, 999)
    later = encode(2_000, 0)
    assert earlier < later


def test_rejects_out_of_range() -> None:
    with pytest.raises(ValueError):
        encode(MAX_TIME + 1, 0)
    with pytest.raises(ValueError):
        encode(0, MAX_RANDOM + 1)


def test_is_valid_rejects_bad_input() -> None:
    assert not is_valid("too-short")
    assert not is_valid("I" * 26)  # I is not in the Crockford alphabet
    assert not is_valid(123)  # type: ignore[arg-type]
