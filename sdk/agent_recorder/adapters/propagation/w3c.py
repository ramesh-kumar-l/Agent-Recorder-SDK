"""W3C TraceContext propagation codec (Phase 8).

Encodes/decodes the ``traceparent`` header and provides ``inject``/``extract``
helpers that follow the shape of the OTel Propagator API without importing OTel.

The ``carrier`` is any ``dict[str, str]`` (HTTP header dict, message envelope,
etc.).  Header names are case-insensitive on the extract side; inject always
writes lowercase names.

Format: ``00-{trace_id}-{parent_id}-{flags}``
  - version byte:  ``00`` (only version currently defined)
  - trace_id:      32 lowercase hex chars
  - parent_id:     16 lowercase hex chars
  - flags:         2 lowercase hex chars

``tracestate`` is parsed through on extract (round-trip safe) but not generated
on inject — multi-vendor baggage is out of scope (ADR-0011).

See adrs/0011-performance-scale.md.
"""

from __future__ import annotations

import re

from agent_recorder.domain.trace_context import TraceContext

_TRACEPARENT_RE = re.compile(
    r"^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$"
)

_TRACEPARENT_HEADER = "traceparent"


def decode(header: str) -> TraceContext | None:
    """Parse a ``traceparent`` header value into a :class:`TraceContext`.

    Returns ``None`` for any malformed input (lenient — spec-mandated behaviour).
    """
    m = _TRACEPARENT_RE.match(header.strip().lower())
    if m is None:
        return None
    trace_id, parent_id, flags_hex = m.group(1), m.group(2), m.group(3)
    # All-zero IDs are invalid per the spec.
    if trace_id == "0" * 32 or parent_id == "0" * 16:
        return None
    return TraceContext(trace_id=trace_id, parent_id=parent_id, flags=int(flags_hex, 16))


def encode(ctx: TraceContext) -> str:
    """Render a :class:`TraceContext` as a ``traceparent`` header value."""
    return f"00-{ctx.trace_id}-{ctx.parent_id}-{ctx.flags:02x}"


def inject(carrier: dict[str, str], trace_id: str, parent_id: str, *, sampled: bool = True) -> None:
    """Write a ``traceparent`` header into *carrier*.

    Args:
        carrier:   mutable dict representing HTTP headers or a message envelope.
        trace_id:  32 lowercase hex chars (128-bit W3C trace id).
        parent_id: 16 lowercase hex chars (64-bit W3C parent span id).
        sampled:   whether to set the sampling bit in the flags byte.
    """
    flags = 0x01 if sampled else 0x00
    carrier[_TRACEPARENT_HEADER] = f"00-{trace_id}-{parent_id}-{flags:02x}"


def extract(carrier: dict[str, str]) -> TraceContext | None:
    """Read a :class:`TraceContext` from *carrier* (case-insensitive lookup).

    Returns ``None`` if no valid ``traceparent`` header is present.
    """
    # Case-insensitive header lookup.
    for key, value in carrier.items():
        if key.lower() == _TRACEPARENT_HEADER:
            return decode(value)
    return None
