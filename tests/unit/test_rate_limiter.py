"""Tests for TokenBucketRateLimiter (Phase 9)."""

from __future__ import annotations

import threading
import time

import pytest

from agent_recorder.adapters.rate_limit.token_bucket import (
    TokenBucketRateLimiter,
    _Bucket,
)

# ---------------------------------------------------------------------------
# _Bucket
# ---------------------------------------------------------------------------


def test_bucket_allows_up_to_capacity() -> None:
    bucket = _Bucket(rate=10.0)  # capacity = max(1, 10) = 10 tokens
    allowed = sum(1 for _ in range(15) if bucket.consume())
    assert allowed == 10


def test_bucket_refills_over_time() -> None:
    bucket = _Bucket(rate=100.0)  # 100 tokens/second
    # drain bucket
    while bucket.consume():
        pass
    time.sleep(0.05)  # wait 50ms → ~5 new tokens
    allowed = sum(1 for _ in range(10) if bucket.consume())
    assert allowed >= 4  # conservative: at least 4 tokens refilled


def test_bucket_retry_after_zero_when_tokens_available() -> None:
    bucket = _Bucket(rate=10.0)
    assert bucket.seconds_until_allowed() == 0.0


def test_bucket_retry_after_positive_when_exhausted() -> None:
    bucket = _Bucket(rate=1.0)  # 1 token/second, capacity=1
    bucket.consume()  # drain
    after = bucket.seconds_until_allowed()
    assert 0.0 < after <= 1.0


# ---------------------------------------------------------------------------
# TokenBucketRateLimiter
# ---------------------------------------------------------------------------


def test_rate_must_be_positive() -> None:
    with pytest.raises(ValueError, match="must be > 0"):
        TokenBucketRateLimiter(0.0)
    with pytest.raises(ValueError, match="must be > 0"):
        TokenBucketRateLimiter(-1.0)


def test_allows_up_to_burst_then_blocks() -> None:
    limiter = TokenBucketRateLimiter(rate_per_second=5.0)
    allowed = 0
    denied = 0
    for _ in range(10):
        if limiter.is_allowed("alice"):
            allowed += 1
        else:
            denied += 1
    assert allowed == 5
    assert denied == 5


def test_independent_buckets_per_principal() -> None:
    limiter = TokenBucketRateLimiter(rate_per_second=2.0)
    # drain alice
    limiter.is_allowed("alice")
    limiter.is_allowed("alice")
    assert not limiter.is_allowed("alice")
    # bob's bucket is independent
    assert limiter.is_allowed("bob")


def test_retry_after_zero_when_allowed() -> None:
    limiter = TokenBucketRateLimiter(rate_per_second=100.0)
    assert limiter.retry_after("alice") == 0.0


def test_retry_after_positive_when_exhausted() -> None:
    limiter = TokenBucketRateLimiter(rate_per_second=1.0)
    limiter.is_allowed("alice")  # drain
    after = limiter.retry_after("alice")
    assert 0.0 < after <= 1.0


def test_thread_safety() -> None:
    # 50 threads each call is_allowed once. Capacity = max(1, 1000) = 1000 tokens,
    # so all 50 requests should be allowed; no race-condition double-consumption.
    limiter = TokenBucketRateLimiter(rate_per_second=1000.0)
    results: list[bool] = []
    lock = threading.Lock()

    def worker() -> None:
        result = limiter.is_allowed("shared")
        with lock:
            results.append(result)

    threads = [threading.Thread(target=worker) for _ in range(50)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert len(results) == 50
    assert all(results)  # all allowed — bucket had 1000 tokens, only 50 consumed


def test_ports_protocol_satisfied() -> None:
    from agent_recorder.ports.rate_limiter import RateLimiter

    limiter = TokenBucketRateLimiter(rate_per_second=10.0)
    assert isinstance(limiter, RateLimiter)
