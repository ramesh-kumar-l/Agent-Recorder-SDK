"""Snapshot <-> dict <-> JSON bytes conversion.

Mirrors the trace/replay/diff codecs: ``snapshot_to_dict``/``snapshot_from_dict``
round-trip exactly, and ``canonical_bytes`` (reused from json_codec) gives
deterministic bytes for the determinism harness. ``created_at`` serializes via
RFC3339. See project-memory-bank/09-storage-model.md.
"""

from __future__ import annotations

from typing import Any

from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.snapshot import (
    MemoryRef,
    PolicyRef,
    PromptContext,
    PromptMessage,
    Snapshot,
    ToolSpec,
)
from agent_recorder.domain.value_objects import Redaction, RedactionStrategy
from agent_recorder.serialization.timefmt import iso_to_ns, ns_to_iso

# ---------------------------------------------------------------- encode ----


def _prompt_to_dict(p: PromptContext | None) -> dict[str, Any] | None:
    if p is None:
        return None
    return {
        "system": p.system,
        "messages": [{"role": m.role, "content": m.content} for m in p.messages],
        "template": p.template,
    }


def _memory_ref_to_dict(r: MemoryRef) -> dict[str, Any]:
    return {"memory_id": r.memory_id, "version": r.version}


def _policy_to_dict(p: PolicyRef | None) -> dict[str, Any] | None:
    if p is None:
        return None
    return {"policy_id": p.policy_id, "version": p.version}


def _tool_to_dict(t: ToolSpec) -> dict[str, Any]:
    return {"name": t.name, "version": t.version, "description": t.description}


def _redaction_to_dict(r: Redaction) -> dict[str, Any]:
    return {"field_path": r.field_path, "strategy": r.strategy.value, "reason": r.reason}


def snapshot_to_dict(s: Snapshot) -> dict[str, Any]:
    """Convert a Snapshot to its wire-form dict."""
    return {
        "snapshot_id": str(s.snapshot_id),
        "scope": s.scope,
        "created_at": ns_to_iso(s.created_at),
        "trace_id": None if s.trace_id is None else str(s.trace_id),
        "prompt": _prompt_to_dict(s.prompt),
        "memory_refs": [_memory_ref_to_dict(r) for r in s.memory_refs],
        "policy": _policy_to_dict(s.policy),
        "tools": [_tool_to_dict(t) for t in s.tools],
        "env": s.env,
        "redactions": [_redaction_to_dict(r) for r in s.redactions],
    }


# ---------------------------------------------------------------- decode ----


def _prompt_from_dict(d: dict[str, Any] | None) -> PromptContext | None:
    if not d:
        return None
    return PromptContext(
        system=d.get("system"),
        messages=tuple(
            PromptMessage(role=m["role"], content=m["content"])
            for m in d.get("messages") or ()
        ),
        template=d.get("template"),
    )


def _policy_from_dict(d: dict[str, Any] | None) -> PolicyRef | None:
    if not d:
        return None
    return PolicyRef(policy_id=d["policy_id"], version=d["version"])


def _redaction_from_dict(d: dict[str, Any]) -> Redaction:
    return Redaction(
        field_path=d["field_path"],
        strategy=RedactionStrategy(d["strategy"]),
        reason=d.get("reason", ""),
    )


def snapshot_from_dict(d: dict[str, Any]) -> Snapshot:
    """Reconstruct a Snapshot from its wire-form dict."""
    trace_id = d.get("trace_id")
    return Snapshot(
        snapshot_id=TraceId(d["snapshot_id"]),
        scope=d["scope"],
        created_at=iso_to_ns(d["created_at"]),
        trace_id=None if trace_id is None else TraceId(trace_id),
        prompt=_prompt_from_dict(d.get("prompt")),
        memory_refs=tuple(
            MemoryRef(memory_id=r["memory_id"], version=r["version"])
            for r in d.get("memory_refs") or ()
        ),
        policy=_policy_from_dict(d.get("policy")),
        tools=tuple(
            ToolSpec(
                name=t["name"],
                version=t.get("version"),
                description=t.get("description"),
            )
            for t in d.get("tools") or ()
        ),
        env=dict(d.get("env") or {}),
        redactions=tuple(_redaction_from_dict(r) for r in d.get("redactions") or ()),
    )
