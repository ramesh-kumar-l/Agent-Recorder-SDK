"""Redactor port: neutralise sensitive data BEFORE persistence.

The redactor operates on the dict (wire) form of a trace because that is the
exact shape that will be written to disk — redacting there guarantees nothing
sensitive reaches the store. It returns the redacted payload plus an auditable
list of what it changed. See project-memory-bank/10-security-model.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable

from agent_recorder.domain.value_objects import Redaction


@dataclass(frozen=True, slots=True)
class RedactionResult:
    """A redacted payload and the record of every change applied to it."""

    payload: dict[str, Any]
    redactions: tuple[Redaction, ...]


@runtime_checkable
class Redactor(Protocol):
    """Applies redaction rules to a trace's wire-form payload."""

    def redact(self, payload: dict[str, Any]) -> RedactionResult: ...
