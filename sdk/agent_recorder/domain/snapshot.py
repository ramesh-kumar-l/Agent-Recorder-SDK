"""The Snapshot aggregate: the agent's context state at a point in time.

A Snapshot captures *what the agent saw* — the prompt material, the SCP memories
it had in scope (by reference), the governing policy (by reference), the tools
available to it, and the runtime environment. It is a pure, immutable artifact:
memory and policy are stored as **references only** (id + version), never as SCP
content, honouring the trust boundary. Capturing the same context with the same
injected ports yields a byte-identical snapshot. See
project-memory-bank/10-context references in 09-storage-model.md and
11-trust-boundaries.md.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.value_objects import Redaction


class SnapshotScope(str, Enum):
    """A dimension of agent context a snapshot can carry."""

    PROMPT = "prompt"
    MEMORY = "memory"
    POLICY = "policy"
    TOOLS = "tools"
    ENV = "env"


@dataclass(frozen=True, slots=True)
class PromptMessage:
    """One message in a chat-style prompt (role + content)."""

    role: str
    content: str


@dataclass(frozen=True, slots=True)
class PromptContext:
    """The prompt material the agent was operating with."""

    system: str | None = None
    messages: tuple[PromptMessage, ...] = ()
    template: str | None = None


@dataclass(frozen=True, slots=True)
class MemoryRef:
    """A reference to an SCP memory. We store the reference, never the content."""

    memory_id: str
    version: str


@dataclass(frozen=True, slots=True)
class PolicyRef:
    """A reference to a governance/policy snapshot. Recorder never authors policy."""

    policy_id: str
    version: str


@dataclass(frozen=True, slots=True)
class ToolSpec:
    """One tool available to the agent (its registry entry)."""

    name: str
    version: str | None = None
    description: str | None = None


@dataclass(frozen=True, slots=True)
class Snapshot:
    """An immutable capture of the agent's context state at a point in time."""

    snapshot_id: TraceId
    scope: str
    created_at: int  # epoch nanoseconds, UTC
    trace_id: TraceId | None = None
    prompt: PromptContext | None = None
    memory_refs: tuple[MemoryRef, ...] = ()
    policy: PolicyRef | None = None
    tools: tuple[ToolSpec, ...] = ()
    env: dict[str, Any] = field(default_factory=dict)
    redactions: tuple[Redaction, ...] = ()

    @property
    def populated_scopes(self) -> tuple[SnapshotScope, ...]:
        """Which context dimensions actually carry data, in canonical order."""
        scopes: list[SnapshotScope] = []
        if self.prompt is not None:
            scopes.append(SnapshotScope.PROMPT)
        if self.memory_refs:
            scopes.append(SnapshotScope.MEMORY)
        if self.policy is not None:
            scopes.append(SnapshotScope.POLICY)
        if self.tools:
            scopes.append(SnapshotScope.TOOLS)
        if self.env:
            scopes.append(SnapshotScope.ENV)
        return tuple(scopes)

    @property
    def is_empty(self) -> bool:
        """True if no context dimension carries data."""
        return not self.populated_scopes
