"""Serializer port: convert a Trace to/from a byte representation.

The canonical implementation is JSON (adapters/... via serialization/json_codec).
A separate port lets us add compact binary formats later without touching the
domain. See project-memory-bank/06-trace-model.md.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from agent_recorder.domain.trace import Trace


@runtime_checkable
class Serializer(Protocol):
    """Encodes and decodes traces. Implementations must round-trip exactly."""

    def to_bytes(self, trace: Trace) -> bytes: ...

    def from_bytes(self, data: bytes) -> Trace: ...
