"""Span comparison primitives: comparable view, content hash, field deltas.

Diffing compares the *meaningful* part of a span — its kind, name, status,
attributes and error — and deliberately ignores volatile identity/timing fields
(``span_id``, timestamps) that change between runs without representing a
behavioural difference. ``content_hash`` gives a position-independent identity
used for move detection. See project-memory-bank/08-diff-model.md.
"""

from __future__ import annotations

import hashlib
from typing import Any

from agent_recorder.domain.diff import FieldDelta
from agent_recorder.domain.span import Span
from agent_recorder.serialization.json_codec import canonical_bytes


def comparable(span: Span) -> dict[str, Any]:
    """The behaviour-bearing fields of a span, used for equality and deltas."""
    return {
        "status": span.status.value,
        "attributes": span.attributes,
        "error": (
            None
            if span.error is None
            else {"type": span.error.type, "message": span.error.message}
        ),
    }


def content_hash(span: Span) -> str:
    """Position-independent identity hash (kind + name + comparable view)."""
    payload = {"kind": span.kind.value, "name": span.name, **comparable(span)}
    return hashlib.sha256(canonical_bytes(payload)).hexdigest()


def field_deltas(left: Span, right: Span) -> tuple[FieldDelta, ...]:
    """Flattened field-level differences between two aligned spans."""
    deltas: list[FieldDelta] = []
    _walk(comparable(left), comparable(right), "", deltas)
    return tuple(deltas)


_MISSING = object()


def _walk(left: Any, right: Any, path: str, out: list[FieldDelta]) -> None:
    if isinstance(left, dict) and isinstance(right, dict):
        for key in sorted(set(left) | set(right)):
            child = f"{path}.{key}" if path else key
            _walk(left.get(key, _MISSING), right.get(key, _MISSING), child, out)
        return
    if left != right:
        out.append(
            FieldDelta(
                path=path,
                left=None if left is _MISSING else left,
                right=None if right is _MISSING else right,
            )
        )
