"""SystemClock: the production Clock backed by the OS wall clock."""

from __future__ import annotations

import time


class SystemClock:
    """Returns the current UTC time in epoch nanoseconds."""

    def now_ns(self) -> int:
        return time.time_ns()
