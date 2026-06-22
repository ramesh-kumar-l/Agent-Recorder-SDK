"""Retention policy and sweep results (Phase 7).

A ``RetentionPolicy`` is a pure declaration; the application-layer
``RetentionService`` applies it by deleting expired traces/snapshots through
the existing store ports. Erasure (right-to-be-forgotten) deletes a single
trace on demand. See adrs/0010-data-governance.md.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class RetentionPolicy:
    """Keep-rules. ``None`` means unlimited for that dimension."""

    max_age_seconds: int | None = None  # delete records older than this
    max_count: int | None = None  # keep only the newest N records

    @property
    def is_noop(self) -> bool:
        return self.max_age_seconds is None and self.max_count is None


@dataclass(frozen=True, slots=True)
class RetentionResult:
    """What a single sweep examined and removed."""

    scanned: int
    deleted_traces: tuple[str, ...]
    deleted_snapshots: tuple[str, ...]

    @property
    def deleted_count(self) -> int:
        return len(self.deleted_traces) + len(self.deleted_snapshots)
