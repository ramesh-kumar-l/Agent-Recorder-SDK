"""Nanosecond-precision UTC timestamp formatting.

The domain stores epoch nanoseconds (int). On the wire we use RFC3339 with a
9-digit fractional second so no precision is lost, since Python's ``datetime``
only carries microseconds. See project-memory-bank/06-trace-model.md.
"""

from __future__ import annotations

from datetime import datetime, timezone

_NS_PER_SEC = 1_000_000_000


def ns_to_iso(ns: int) -> str:
    """Format epoch nanoseconds as ``YYYY-MM-DDTHH:MM:SS.fffffffffZ`` (UTC)."""
    seconds, nanos = divmod(ns, _NS_PER_SEC)
    dt = datetime.fromtimestamp(seconds, tz=timezone.utc)
    return f"{dt.strftime('%Y-%m-%dT%H:%M:%S')}.{nanos:09d}Z"


def iso_to_ns(value: str) -> int:
    """Parse an RFC3339 UTC timestamp back to epoch nanoseconds."""
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1]
    if "." in text:
        date_part, frac = text.split(".", 1)
        frac = (frac + "000000000")[:9]
        nanos = int(frac)
    else:
        date_part, nanos = text, 0
    dt = datetime.strptime(date_part, "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    return int(dt.timestamp()) * _NS_PER_SEC + nanos
