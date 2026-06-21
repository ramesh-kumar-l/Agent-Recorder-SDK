"""SnapshotEngine: the Context Snapshot use case.

Assembles the agent's context state into an immutable ``Snapshot``, redacts
sensitive data **before persistence** (PII in prompts/env never reaches the
store), persists it, and returns it. Memory and policy are captured as
references only — Recorder never stores SCP-owned content (trust boundary).

Snapshot capture is an explicit operation invoked with context the caller has
already assembled (not auto-instrumented onto the per-step hot path), so it
surfaces failures as typed errors rather than degrading silently. Determinism
comes from injected ports — a frozen Clock/IdGen yields a byte-identical
snapshot. See project-memory-bank/09-storage-model.md and 11-trust-boundaries.md.
"""

from __future__ import annotations

from collections.abc import Iterable

from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.snapshot import (
    MemoryRef,
    PolicyRef,
    PromptContext,
    Snapshot,
    ToolSpec,
)
from agent_recorder.ports.clock import Clock
from agent_recorder.ports.id_gen import IdGen
from agent_recorder.ports.redactor import Redactor
from agent_recorder.ports.snapshot_store import SnapshotStore
from agent_recorder.serialization.snapshot_codec import (
    snapshot_from_dict,
    snapshot_to_dict,
)


class SnapshotEngine:
    """Captures, redacts and persists agent context snapshots."""

    def __init__(
        self,
        *,
        clock: Clock,
        id_gen: IdGen,
        redactor: Redactor,
        store: SnapshotStore,
    ) -> None:
        self._clock = clock
        self._id_gen = id_gen
        self._redactor = redactor
        self._store = store

    def capture(
        self,
        scope: str,
        *,
        prompt: PromptContext | None = None,
        memory_refs: Iterable[MemoryRef] = (),
        policy: PolicyRef | None = None,
        tools: Iterable[ToolSpec] = (),
        env: dict[str, object] | None = None,
        trace_id: TraceId | None = None,
    ) -> Snapshot:
        """Capture, redact and persist a context snapshot; return the stored form."""
        snapshot = Snapshot(
            snapshot_id=self._id_gen.new_trace_id(),
            scope=scope,
            created_at=self._clock.now_ns(),
            trace_id=trace_id,
            prompt=prompt,
            memory_refs=tuple(memory_refs),
            policy=policy,
            tools=tuple(tools),
            env=dict(env or {}),
        )
        snapshot = self._redact(snapshot)
        self._store.put(snapshot)
        return snapshot

    def get(self, snapshot_id: TraceId) -> Snapshot | None:
        return self._store.get(snapshot_id)

    def list_ids(self) -> list[TraceId]:
        return self._store.list_ids()

    def _redact(self, snapshot: Snapshot) -> Snapshot:
        payload = snapshot_to_dict(snapshot)
        result = self._redactor.redact(payload)
        redacted = result.payload
        redacted["redactions"] = [
            {
                "field_path": r.field_path,
                "strategy": r.strategy.value,
                "reason": r.reason,
            }
            for r in result.redactions
        ]
        return snapshot_from_dict(redacted)
