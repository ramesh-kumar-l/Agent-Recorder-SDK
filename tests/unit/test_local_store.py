"""LocalJSONStore and LocalBlobStore behaviour."""

from __future__ import annotations

from pathlib import Path

from agent_recorder.adapters.storage.local_blob_store import LocalBlobStore
from agent_recorder.adapters.storage.local_json_store import LocalJSONStore
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.trace import Trace


def _trace(trace_id: str) -> Trace:
    return Trace(trace_id=TraceId(trace_id), name="n", started_at=0, ended_at=1)


def test_put_get_round_trip(tmp_path: Path) -> None:
    store = LocalJSONStore(tmp_path)
    trace = _trace("01J0000000000000000000000A")
    store.put(trace)
    assert store.get(trace.trace_id) == trace


def test_get_missing_returns_none(tmp_path: Path) -> None:
    assert LocalJSONStore(tmp_path).get(TraceId("01J0000000000000000000000Z")) is None


def test_list_ids_newest_first(tmp_path: Path) -> None:
    store = LocalJSONStore(tmp_path)
    store.put(_trace("01J0000000000000000000000A"))
    store.put(_trace("01J0000000000000000000000B"))
    assert store.list_ids() == [
        TraceId("01J0000000000000000000000B"),
        TraceId("01J0000000000000000000000A"),
    ]


def test_delete(tmp_path: Path) -> None:
    store = LocalJSONStore(tmp_path)
    trace = _trace("01J0000000000000000000000A")
    store.put(trace)
    assert store.delete(trace.trace_id) is True
    assert store.delete(trace.trace_id) is False


def test_blob_store_is_content_addressed(tmp_path: Path) -> None:
    blobs = LocalBlobStore(tmp_path)
    ref1 = blobs.put(b"hello")
    ref2 = blobs.put(b"hello")
    assert ref1 == ref2
    assert blobs.exists(ref1)
    assert blobs.get(ref1) == b"hello"
    assert blobs.get("deadbeef") is None
