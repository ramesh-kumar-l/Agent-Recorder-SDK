"""RateLimiter port (Phase 9).

Implementations decide per-principal whether a request is within the rate limit.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class RateLimiter(Protocol):
    """Check whether a request from principal_id is within the configured limit."""

    def is_allowed(self, principal_id: str) -> bool:
        """Return True if the request is allowed, False if rate-limited."""
        ...

    def retry_after(self, principal_id: str) -> float:
        """Return seconds to wait before the next request would be allowed."""
        ...
