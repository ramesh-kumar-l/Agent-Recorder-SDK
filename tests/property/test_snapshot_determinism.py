"""Determinism harness: a snapshot is byte-stable and round-trips exactly.

A snapshot is built only from the supplied context plus injected ports, so two
captures of the same context with freshly-seeded frozen Clock/IdGen must
serialize to identical canonical bytes. See project-memory-bank/09-storage-model.md.
"""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from agent_recorder.application.snapshot.engine import SnapshotEngine
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.snapshot import (
    MemoryRef,
    PromptContext,
    PromptMessage,
    Snapshot,
    ToolSpec,
)
from agent_recorder.redaction.default_redactor import NoopRedactor
from agent_recorder.serialization.json_codec import canonical_bytes
from agent_recorder.serialization.snapshot_codec import (
    snapshot_from_dict,
    snapshot_to_dict,
)
from agent_recorder.testing import FrozenClock, SequenceIdGen


class _NullStore:
    def put(self, snapshot: Snapshot) -> None: ...
    def get(self, snapshot_id: TraceId) -> Snapshot | None:
        return None
    def list_ids(self) -> list[TraceId]:
        return []
    def delete(self, snapshot_id: TraceId) -> bool:
        return False


def _fresh_engine() -> SnapshotEngine:
    return SnapshotEngine(
        clock=FrozenClock(start_ns=5_000),
        id_gen=SequenceIdGen(time_ms=8),
        redactor=NoopRedactor(),
        store=_NullStore(),
    )


_text = st.text(max_size=40)


@st.composite
def _context(draw: st.DrawFn) -> dict[str, object]:
    return {
        "scope": draw(_text),
        "prompt": PromptContext(
            system=draw(st.none() | _text),
            messages=tuple(
                PromptMessage(role="user", content=c)
                for c in draw(st.lists(_text, max_size=4))
            ),
        ),
        "memory_refs": [
            MemoryRef(memory_id=m, version="v1")
            for m in draw(st.lists(_text, max_size=3))
        ],
        "tools": [ToolSpec(name=t) for t in draw(st.lists(_text, max_size=3))],
        "env": draw(st.dictionaries(_text, _text, max_size=3)),
    }


@given(_context())
def test_snapshot_is_byte_stable(ctx: dict[str, object]) -> None:
    first = canonical_bytes(snapshot_to_dict(_fresh_engine().capture(**ctx)))  # type: ignore[arg-type]
    second = canonical_bytes(snapshot_to_dict(_fresh_engine().capture(**ctx)))  # type: ignore[arg-type]
    assert first == second


@given(_context())
def test_snapshot_round_trips(ctx: dict[str, object]) -> None:
    snap = _fresh_engine().capture(**ctx)  # type: ignore[arg-type]
    assert snapshot_from_dict(snapshot_to_dict(snap)) == snap
