"""MetricsRegistry: in-process counters/gauges with Prometheus text output.

Zero extra dependencies. Thread-safe via a single RLock. Serializes to the
Prometheus text exposition format (stable since 2014). See adrs/0012-multi-tenant-saas.md.

Format reference: https://prometheus.io/docs/instrumenting/exposition_formats/
"""

from __future__ import annotations

import threading


class MetricsRegistry:
    """Thread-safe counter and gauge registry with Prometheus text serialization."""

    def __init__(self) -> None:
        self._counters: dict[str, dict[tuple[tuple[str, str], ...], float]] = {}
        self._gauges: dict[str, dict[tuple[tuple[str, str], ...], float]] = {}
        self._descriptions: dict[str, str] = {}
        self._lock = threading.RLock()

    # ------------------------------------------------------------------
    # Writes
    # ------------------------------------------------------------------

    def increment(
        self,
        name: str,
        labels: dict[str, str] | None = None,
        *,
        description: str = "",
        amount: float = 1.0,
    ) -> None:
        """Increment a counter by *amount* (default 1)."""
        key = _label_key(labels)
        with self._lock:
            self._descriptions.setdefault(name, description)
            bucket = self._counters.setdefault(name, {})
            bucket[key] = bucket.get(key, 0.0) + amount

    def set_gauge(
        self,
        name: str,
        value: float,
        labels: dict[str, str] | None = None,
        *,
        description: str = "",
    ) -> None:
        """Set a gauge to *value*."""
        key = _label_key(labels)
        with self._lock:
            self._descriptions.setdefault(name, description)
            self._gauges.setdefault(name, {})[key] = value

    # ------------------------------------------------------------------
    # Reads
    # ------------------------------------------------------------------

    def get_counter(self, name: str, labels: dict[str, str] | None = None) -> float:
        """Return current counter value (0.0 if never incremented)."""
        key = _label_key(labels)
        with self._lock:
            return self._counters.get(name, {}).get(key, 0.0)

    def get_gauge(self, name: str, labels: dict[str, str] | None = None) -> float:
        """Return current gauge value (0.0 if never set)."""
        key = _label_key(labels)
        with self._lock:
            return self._gauges.get(name, {}).get(key, 0.0)

    # ------------------------------------------------------------------
    # Serialization
    # ------------------------------------------------------------------

    def render(self) -> str:
        """Return all metrics in Prometheus text exposition format."""
        lines: list[str] = []
        with self._lock:
            counters = {n: dict(s) for n, s in self._counters.items()}
            gauges = {n: dict(s) for n, s in self._gauges.items()}
            descs = dict(self._descriptions)

        for name, series in sorted(counters.items()):
            desc = descs.get(name, "")
            if desc:
                lines.append(f"# HELP {name} {desc}")
            lines.append(f"# TYPE {name} counter")
            for label_key, value in sorted(series.items()):
                lines.append(_metric_line(name, label_key, value))

        for name, series in sorted(gauges.items()):
            desc = descs.get(name, "")
            if desc:
                lines.append(f"# HELP {name} {desc}")
            lines.append(f"# TYPE {name} gauge")
            for label_key, value in sorted(series.items()):
                lines.append(_metric_line(name, label_key, value))

        return "\n".join(lines) + ("\n" if lines else "")


# ------------------------------------------------------------------
# Private helpers
# ------------------------------------------------------------------


def _label_key(labels: dict[str, str] | None) -> tuple[tuple[str, str], ...]:
    if not labels:
        return ()
    return tuple(sorted(labels.items()))


def _metric_line(
    name: str, label_key: tuple[tuple[str, str], ...], value: float
) -> str:
    if not label_key:
        return f"{name} {value:g}"
    pairs = ",".join(f'{k}="{v}"' for k, v in label_key)
    return f"{name}{{{pairs}}} {value:g}"
