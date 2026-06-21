"""Serialization: domain <-> JSON wire form, with deterministic ordering."""

from agent_recorder.serialization.json_codec import (
    canonical_bytes,
    trace_from_dict,
    trace_to_dict,
)

__all__ = ["trace_to_dict", "trace_from_dict", "canonical_bytes"]
