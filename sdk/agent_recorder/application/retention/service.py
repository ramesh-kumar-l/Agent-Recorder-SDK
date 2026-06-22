"""RetentionService: apply a RetentionPolicy and perform erasure (Phase 7).

Age is read straight from the ULID timestamp embedded in each id, so a sweep
never has to load record bodies. Deletion goes through the existing store
``delete`` ports, so it works for every backend. Erasure deletes a single trace
on demand (right-to-be-forgotten). See adrs/0010-data-governance.md.
"""

from __future__ import annotations

from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.retention import RetentionPolicy, RetentionResult
from agent_recorder.domain.ulid import decode_time
from agent_recorder.ports.clock import Clock
from agent_recorder.ports.snapshot_store import SnapshotStore
from agent_recorder.ports.store import TraceStore


class RetentionService:
    """Sweeps expired traces/snapshots and erases on demand."""

    def __init__(
        self, *, trace_store: TraceStore, snapshot_store: SnapshotStore, clock: Clock
    ) -> None:
        self._traces = trace_store
        self._snapshots = snapshot_store
        self._clock = clock

    def sweep(self, policy: RetentionPolicy) -> RetentionResult:
        if policy.is_noop:
            return RetentionResult(scanned=0, deleted_traces=(), deleted_snapshots=())
        trace_ids = self._traces.list_ids()
        snap_ids = self._snapshots.list_ids()
        deleted_traces = tuple(
            str(tid) for tid in self._expired(trace_ids, policy) if self._traces.delete(tid)
        )
        deleted_snaps = tuple(
            str(sid)
            for sid in self._expired(snap_ids, policy)
            if self._snapshots.delete(sid)
        )
        return RetentionResult(
            scanned=len(trace_ids) + len(snap_ids),
            deleted_traces=deleted_traces,
            deleted_snapshots=deleted_snaps,
        )

    def erase_trace(self, trace_id: TraceId) -> bool:
        """Delete one trace immediately. Returns True if it existed."""
        return self._traces.delete(trace_id)

    def _expired(self, ids: list[TraceId], policy: RetentionPolicy) -> list[TraceId]:
        # ``ids`` arrive newest-first (reverse ULID order).
        doomed: set[TraceId] = set()
        if policy.max_count is not None:
            doomed.update(ids[policy.max_count :])
        if policy.max_age_seconds is not None:
            now_ms = self._clock.now_ns() // 1_000_000
            cutoff_ms = now_ms - policy.max_age_seconds * 1000
            doomed.update(i for i in ids if decode_time(str(i)) < cutoff_ms)
        return [i for i in ids if i in doomed]
