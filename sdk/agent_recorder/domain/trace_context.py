"""W3C TraceContext domain type (Phase 8).

``TraceContext`` carries the upstream distributed-tracing context from an
inbound ``traceparent`` header. It is a pure value object — no I/O, no imports
beyond the stdlib dataclasses module.

Format (W3C Trace Context Level 1, https://www.w3.org/TR/trace-context/):
    traceparent = "00-{trace_id}-{parent_id}-{flags}"
    trace_id    = 32 lowercase hex chars (128-bit)
    parent_id   = 16 lowercase hex chars (64-bit)
    flags       = 2 lowercase hex chars (8-bit; bit 0 = sampled)

See adrs/0011-performance-scale.md.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class TraceContext:
    """Upstream distributed-tracing context from a W3C ``traceparent`` header."""

    trace_id: str   # 32 lowercase hex chars (128-bit)
    parent_id: str  # 16 lowercase hex chars (64-bit)
    flags: int      # 8-bit trace flags

    def __post_init__(self) -> None:
        if len(self.trace_id) != 32 or not _is_hex(self.trace_id):
            raise ValueError(f"trace_id must be 32 hex chars, got {self.trace_id!r}")
        if len(self.parent_id) != 16 or not _is_hex(self.parent_id):
            raise ValueError(f"parent_id must be 16 hex chars, got {self.parent_id!r}")
        if not 0 <= self.flags <= 0xFF:
            raise ValueError(f"flags must be 0–255, got {self.flags!r}")

    @property
    def sampled(self) -> bool:
        """True when the sampling bit (LSB of flags) is set."""
        return bool(self.flags & 0x01)

    def with_sampled(self, sampled: bool) -> TraceContext:
        """Return a copy with the sampling bit set or cleared."""
        new_flags = (self.flags | 0x01) if sampled else (self.flags & ~0x01)
        return TraceContext(self.trace_id, self.parent_id, new_flags)


def _is_hex(s: str) -> bool:
    try:
        int(s, 16)
        return True
    except ValueError:
        return False
