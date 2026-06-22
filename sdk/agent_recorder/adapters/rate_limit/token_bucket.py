"""TokenBucketRateLimiter: per-principal rate limiting (Phase 9).

Classic token bucket algorithm using ``time.monotonic()`` — O(1) per check,
stdlib-only, thread-safe. Each principal gets an isolated bucket created lazily
on first access. See adrs/0012-multi-tenant-saas.md.
"""

from __future__ import annotations

import threading
import time


class _Bucket:
    """Single token bucket for one principal.

    Capacity equals one second of tokens (burst = 1 s × rate). Tokens refill
    continuously based on elapsed wall time since the last operation.
    """

    __slots__ = ("_capacity", "_rate", "_tokens", "_last_refill", "_lock")

    def __init__(self, rate: float) -> None:
        self._capacity = max(1.0, rate)
        self._rate = rate
        self._tokens = self._capacity
        self._last_refill = time.monotonic()
        self._lock = threading.Lock()

    def _refill(self, now: float) -> None:
        elapsed = now - self._last_refill
        self._tokens = min(self._capacity, self._tokens + elapsed * self._rate)
        self._last_refill = now

    def consume(self) -> bool:
        """Consume 1 token. Return True if allowed, False if rate-limited."""
        now = time.monotonic()
        with self._lock:
            self._refill(now)
            if self._tokens >= 1.0:
                self._tokens -= 1.0
                return True
            return False

    def seconds_until_allowed(self) -> float:
        """Return seconds until at least 1 token is available (0 if already allowed)."""
        now = time.monotonic()
        with self._lock:
            self._refill(now)
            if self._tokens >= 1.0:
                return 0.0
            return (1.0 - self._tokens) / self._rate


class TokenBucketRateLimiter:
    """Per-principal rate limiter using independent token buckets.

    Buckets are created lazily on first access (double-checked under lock).
    """

    def __init__(self, rate_per_second: float) -> None:
        if rate_per_second <= 0:
            raise ValueError("rate_per_second must be > 0")
        self._rate = rate_per_second
        self._buckets: dict[str, _Bucket] = {}
        self._lock = threading.Lock()

    def _bucket(self, principal_id: str) -> _Bucket:
        if principal_id not in self._buckets:
            with self._lock:
                if principal_id not in self._buckets:
                    self._buckets[principal_id] = _Bucket(self._rate)
        return self._buckets[principal_id]

    def is_allowed(self, principal_id: str) -> bool:
        return self._bucket(principal_id).consume()

    def retry_after(self, principal_id: str) -> float:
        return self._bucket(principal_id).seconds_until_allowed()
