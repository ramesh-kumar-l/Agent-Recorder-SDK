"""SCP adapters. Default implementations are stubs (no live SCP required)."""

from agent_recorder.adapters.scp.stubs import (
    StubScpMemory,
    StubScpQuery,
    StubScpTrust,
)

__all__ = ["StubScpMemory", "StubScpTrust", "StubScpQuery"]
