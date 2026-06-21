"""End-to-end: capture a context snapshot via the facade and read it back."""

from __future__ import annotations

from pathlib import Path

import agent_recorder as ar
from agent_recorder.domain.snapshot import (
    MemoryRef,
    PolicyRef,
    PromptContext,
    PromptMessage,
    SnapshotScope,
    ToolSpec,
)


def test_facade_snapshot_roundtrip(tmp_path: Path) -> None:
    ar.reset()
    ar.configure(path=str(tmp_path / ".agent-recorder"), redaction_enabled=False)
    snap = ar.snapshot(
        "support-agent.run",
        prompt=PromptContext(
            messages=(PromptMessage(role="user", content="hi"),)
        ),
        memory_refs=[MemoryRef("mem-1", "v1")],
        policy=PolicyRef("pol-1", "v1"),
        tools=[ToolSpec("search")],
        env={"model": "gpt-4o"},
    )

    loaded = ar.get_snapshot(str(snap.snapshot_id))
    assert loaded == snap
    assert SnapshotScope.PROMPT in snap.populated_scopes
    assert snap.snapshot_id in ar.list_snapshots()
    ar.reset()


def test_facade_snapshot_redacts_pii(tmp_path: Path) -> None:
    ar.reset()
    ar.configure(path=str(tmp_path / ".agent-recorder"), redact=["email"])
    snap = ar.snapshot(
        "agent.run",
        prompt=PromptContext(
            messages=(PromptMessage(role="user", content="reach me: a@b.com"),)
        ),
    )
    content = snap.prompt.messages[0].content  # type: ignore[union-attr]
    assert "a@b.com" not in content
    assert snap.redactions  # at least one redaction recorded
    ar.reset()
