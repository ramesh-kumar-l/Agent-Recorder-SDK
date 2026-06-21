"""Unit tests for the Context Snapshot engine (Phase 4)."""

from __future__ import annotations

from pathlib import Path

from agent_recorder.adapters.storage.local_snapshot_store import LocalSnapshotStore
from agent_recorder.application.snapshot.engine import SnapshotEngine
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.snapshot import (
    MemoryRef,
    PolicyRef,
    PromptContext,
    PromptMessage,
    SnapshotScope,
    ToolSpec,
)
from agent_recorder.domain.value_objects import RedactionStrategy
from agent_recorder.ports.redactor import Redactor
from agent_recorder.redaction.default_redactor import DefaultRedactor, NoopRedactor
from agent_recorder.serialization.snapshot_codec import (
    snapshot_from_dict,
    snapshot_to_dict,
)
from agent_recorder.testing import FrozenClock, SequenceIdGen


def _engine(path: Path, redactor: Redactor | None = None) -> SnapshotEngine:
    return SnapshotEngine(
        clock=FrozenClock(start_ns=2_000_000_000_000_000_000),
        id_gen=SequenceIdGen(time_ms=4),
        redactor=redactor or NoopRedactor(),
        store=LocalSnapshotStore(path),
    )


def _full_prompt() -> PromptContext:
    return PromptContext(
        system="You are a helpful support agent.",
        messages=(PromptMessage(role="user", content="Where is my order?"),),
        template="support.v1",
    )


def test_capture_populates_all_scopes(store_path: Path) -> None:
    snap = _engine(store_path).capture(
        "support-agent.run",
        prompt=_full_prompt(),
        memory_refs=[MemoryRef("mem-1", "v3")],
        policy=PolicyRef("pol-pii", "2026-06"),
        tools=[ToolSpec("search", version="1.0", description="web search")],
        env={"model": "gpt-4o", "temperature": 0.2},
        trace_id=TraceId("01J0TRACE"),
    )

    assert snap.scope == "support-agent.run"
    assert snap.populated_scopes == (
        SnapshotScope.PROMPT,
        SnapshotScope.MEMORY,
        SnapshotScope.POLICY,
        SnapshotScope.TOOLS,
        SnapshotScope.ENV,
    )
    assert not snap.is_empty


def test_capture_persists_and_reads_back(store_path: Path) -> None:
    engine = _engine(store_path)
    snap = engine.capture("agent.run", env={"model": "gpt-4o"})
    assert engine.get(snap.snapshot_id) == snap


def test_empty_snapshot_has_no_scopes(store_path: Path) -> None:
    snap = _engine(store_path).capture("agent.run")
    assert snap.is_empty
    assert snap.populated_scopes == ()


def test_memory_and_policy_stored_as_references_only(store_path: Path) -> None:
    snap = _engine(store_path).capture(
        "agent.run",
        memory_refs=[MemoryRef("mem-42", "v7")],
        policy=PolicyRef("pol-1", "v1"),
    )
    payload = snapshot_to_dict(snap)
    # Only id + version are persisted — never SCP-owned content.
    assert payload["memory_refs"] == [{"memory_id": "mem-42", "version": "v7"}]
    assert payload["policy"] == {"policy_id": "pol-1", "version": "v1"}


def test_pii_in_prompt_is_redacted_before_persistence(store_path: Path) -> None:
    snap = _engine(store_path, DefaultRedactor()).capture(
        "agent.run",
        prompt=PromptContext(
            messages=(PromptMessage(role="user", content="email jane@acme.com"),),
        ),
    )
    content = snap.prompt.messages[0].content  # type: ignore[union-attr]
    assert "jane@acme.com" not in content
    assert "[REDACTED:email]" in content
    assert any(
        r.field_path == "prompt.messages[0].content" for r in snap.redactions
    )


def test_sensitive_env_field_is_redacted(store_path: Path) -> None:
    snap = _engine(store_path, DefaultRedactor()).capture(
        "agent.run", env={"api_key": "supersecret", "model": "x"}
    )
    assert snap.env["api_key"] == "***REDACTED***"
    assert snap.env["model"] == "x"
    assert any(
        r.field_path == "env.api_key" and r.strategy is RedactionStrategy.MASK
        for r in snap.redactions
    )


def test_codec_round_trip(store_path: Path) -> None:
    snap = _engine(store_path).capture(
        "agent.run",
        prompt=_full_prompt(),
        memory_refs=[MemoryRef("m", "1")],
        policy=PolicyRef("p", "1"),
        tools=[ToolSpec("t")],
        env={"k": "v"},
    )
    assert snapshot_from_dict(snapshot_to_dict(snap)) == snap


def test_store_lists_newest_first_and_deletes(store_path: Path) -> None:
    engine = _engine(store_path)
    first = engine.capture("a")
    second = engine.capture("b")
    assert engine.list_ids() == [second.snapshot_id, first.snapshot_id]
    assert LocalSnapshotStore(store_path).delete(first.snapshot_id) is True
    assert engine.get(first.snapshot_id) is None


def test_get_missing_returns_none(store_path: Path) -> None:
    assert _engine(store_path).get(TraceId("01J0MISSING0000000000000000")) is None


def test_capture_does_not_mutate_caller_env(store_path: Path) -> None:
    env = {"model": "gpt-4o"}
    _engine(store_path, DefaultRedactor()).capture("agent.run", env=env)
    assert env == {"model": "gpt-4o"}  # engine copies; never mutates the caller's dict
