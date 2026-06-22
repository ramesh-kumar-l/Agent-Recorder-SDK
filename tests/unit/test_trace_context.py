"""Tests for TraceContext domain type and W3C propagation codec (Phase 8)."""

from __future__ import annotations

import pytest

from agent_recorder.adapters.propagation.w3c import decode, encode, extract, inject
from agent_recorder.domain.trace_context import TraceContext

_VALID_TRACE_ID = "4bf92f3577b34da6a3ce929d0e0e4736"
_VALID_PARENT_ID = "00f067aa0ba902b7"
_VALID_FLAGS = 0x01


def _ctx(
    trace_id: str = _VALID_TRACE_ID,
    parent_id: str = _VALID_PARENT_ID,
    flags: int = _VALID_FLAGS,
) -> TraceContext:
    return TraceContext(trace_id=trace_id, parent_id=parent_id, flags=flags)


# ---------------------------------------------------------------------------
# TraceContext value object
# ---------------------------------------------------------------------------


def test_trace_context_valid() -> None:
    ctx = _ctx()
    assert ctx.trace_id == _VALID_TRACE_ID
    assert ctx.parent_id == _VALID_PARENT_ID
    assert ctx.flags == 0x01
    assert ctx.sampled is True


def test_trace_context_not_sampled() -> None:
    ctx = _ctx(flags=0x00)
    assert ctx.sampled is False


def test_trace_context_with_sampled_true() -> None:
    ctx = _ctx(flags=0x00).with_sampled(True)
    assert ctx.sampled is True
    assert ctx.flags & 0x01 == 0x01


def test_trace_context_with_sampled_false() -> None:
    ctx = _ctx(flags=0x01).with_sampled(False)
    assert ctx.sampled is False
    assert ctx.flags & 0x01 == 0x00


def test_trace_context_is_frozen() -> None:
    ctx = _ctx()
    with pytest.raises((AttributeError, TypeError)):
        ctx.flags = 0  # type: ignore[misc]


def test_trace_context_bad_trace_id() -> None:
    with pytest.raises(ValueError, match="trace_id"):
        TraceContext(trace_id="short", parent_id=_VALID_PARENT_ID, flags=0)


def test_trace_context_bad_parent_id() -> None:
    with pytest.raises(ValueError, match="parent_id"):
        TraceContext(trace_id=_VALID_TRACE_ID, parent_id="tooshort", flags=0)


def test_trace_context_bad_flags() -> None:
    with pytest.raises(ValueError, match="flags"):
        TraceContext(trace_id=_VALID_TRACE_ID, parent_id=_VALID_PARENT_ID, flags=256)


# ---------------------------------------------------------------------------
# W3C codec: encode / decode
# ---------------------------------------------------------------------------


def test_encode_produces_traceparent() -> None:
    ctx = _ctx()
    header = encode(ctx)
    assert header == f"00-{_VALID_TRACE_ID}-{_VALID_PARENT_ID}-01"


def test_decode_valid_header() -> None:
    header = f"00-{_VALID_TRACE_ID}-{_VALID_PARENT_ID}-01"
    ctx = decode(header)
    assert ctx is not None
    assert ctx.trace_id == _VALID_TRACE_ID
    assert ctx.parent_id == _VALID_PARENT_ID
    assert ctx.sampled is True


def test_decode_roundtrip() -> None:
    ctx = _ctx()
    assert decode(encode(ctx)) == ctx


def test_decode_case_insensitive() -> None:
    header = f"00-{_VALID_TRACE_ID.upper()}-{_VALID_PARENT_ID.upper()}-01"
    ctx = decode(header)
    assert ctx is not None
    assert ctx.trace_id == _VALID_TRACE_ID  # stored lowercase


def test_decode_malformed_returns_none() -> None:
    assert decode("bad-value") is None
    assert decode("") is None
    assert decode("01-" + _VALID_TRACE_ID + "-" + _VALID_PARENT_ID + "-01") is None  # version 01


def test_decode_all_zero_trace_id_returns_none() -> None:
    assert decode(f"00-{'0' * 32}-{_VALID_PARENT_ID}-01") is None


def test_decode_all_zero_parent_id_returns_none() -> None:
    assert decode(f"00-{_VALID_TRACE_ID}-{'0' * 16}-01") is None


# ---------------------------------------------------------------------------
# inject / extract
# ---------------------------------------------------------------------------


def test_inject_writes_traceparent() -> None:
    carrier: dict[str, str] = {}
    inject(carrier, _VALID_TRACE_ID, _VALID_PARENT_ID, sampled=True)
    assert "traceparent" in carrier
    assert carrier["traceparent"].startswith("00-")


def test_inject_not_sampled() -> None:
    carrier: dict[str, str] = {}
    inject(carrier, _VALID_TRACE_ID, _VALID_PARENT_ID, sampled=False)
    ctx = decode(carrier["traceparent"])
    assert ctx is not None
    assert ctx.sampled is False


def test_extract_reads_traceparent() -> None:
    carrier = {"traceparent": f"00-{_VALID_TRACE_ID}-{_VALID_PARENT_ID}-01"}
    ctx = extract(carrier)
    assert ctx is not None
    assert ctx.trace_id == _VALID_TRACE_ID


def test_extract_case_insensitive_header_name() -> None:
    carrier = {"Traceparent": f"00-{_VALID_TRACE_ID}-{_VALID_PARENT_ID}-01"}
    assert extract(carrier) is not None


def test_extract_missing_returns_none() -> None:
    assert extract({}) is None


def test_inject_then_extract_roundtrip() -> None:
    carrier: dict[str, str] = {}
    inject(carrier, _VALID_TRACE_ID, _VALID_PARENT_ID, sampled=True)
    ctx = extract(carrier)
    assert ctx is not None
    assert ctx.trace_id == _VALID_TRACE_ID
    assert ctx.parent_id == _VALID_PARENT_ID
    assert ctx.sampled is True
