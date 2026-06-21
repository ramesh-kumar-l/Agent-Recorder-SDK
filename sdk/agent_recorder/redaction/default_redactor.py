"""DefaultRedactor: walk a trace payload and neutralise sensitive data.

Two rule kinds, applied before persistence:
  * field-name rules   -> redact a value outright when its key is sensitive.
  * value detectors     -> mask matching substrings inside any string value.

Every change is recorded as a ``Redaction`` keyed by a dotted ``field_path`` so
the result is auditable. Redaction fails closed: an unexpected error raises
``RedactionError`` rather than persisting un-redacted data.
See project-memory-bank/10-security-model.md.
"""

from __future__ import annotations

import hashlib
from typing import Any

from agent_recorder.domain.errors import RedactionError
from agent_recorder.domain.value_objects import Redaction, RedactionStrategy
from agent_recorder.ports.redactor import RedactionResult
from agent_recorder.redaction.detectors import (
    ALL_DETECTORS,
    DEFAULT_DETECTOR_NAMES,
    DEFAULT_SENSITIVE_FIELDS,
    Detector,
)

# Keys that carry redaction metadata themselves and must never be walked into,
# to avoid redacting our own audit trail.
_SKIP_KEYS = frozenset({"redactions"})


class NoopRedactor:
    """Redactor that changes nothing. Used when redaction is disabled."""

    def redact(self, payload: dict[str, Any]) -> RedactionResult:
        return RedactionResult(payload=payload, redactions=())


class DefaultRedactor:
    """Configurable field-name + value-detector redactor."""

    def __init__(
        self,
        *,
        fields: frozenset[str] | None = None,
        detectors: frozenset[str] | None = None,
        strategy: RedactionStrategy = RedactionStrategy.MASK,
    ) -> None:
        self._fields = {f.lower() for f in (fields or DEFAULT_SENSITIVE_FIELDS)}
        names = detectors if detectors is not None else DEFAULT_DETECTOR_NAMES
        self._detectors: list[Detector] = [
            ALL_DETECTORS[n] for n in names if n in ALL_DETECTORS
        ]
        self._strategy = strategy

    @classmethod
    def from_rules(cls, rules: list[str]) -> DefaultRedactor:
        """Build from a flat ``redact=[...]`` config list.

        Entries matching a known detector name enable that detector; all other
        entries are treated as additional sensitive field names. The default
        sensitive fields are always included.
        """
        detector_names = {r for r in rules if r in ALL_DETECTORS}
        extra_fields = {r.lower() for r in rules if r not in ALL_DETECTORS}
        return cls(
            fields=frozenset(DEFAULT_SENSITIVE_FIELDS | extra_fields),
            detectors=frozenset(detector_names or DEFAULT_DETECTOR_NAMES),
        )

    def redact(self, payload: dict[str, Any]) -> RedactionResult:
        found: list[Redaction] = []
        try:
            cleaned = self._walk(payload, path="", out=found)
        except RedactionError:
            raise
        except Exception as exc:  # fail closed
            raise RedactionError(f"redaction failed: {exc}") from exc
        return RedactionResult(payload=cleaned, redactions=tuple(found))

    # -- internals ----------------------------------------------------------

    def _walk(self, value: Any, path: str, out: list[Redaction]) -> Any:
        if isinstance(value, dict):
            return self._walk_dict(value, path, out)
        if isinstance(value, list):
            return [
                self._walk(v, f"{path}[{i}]", out) for i, v in enumerate(value)
            ]
        if isinstance(value, str):
            return self._scan_string(value, path, out)
        return value

    def _walk_dict(
        self, value: dict[str, Any], path: str, out: list[Redaction]
    ) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, item in value.items():
            child = f"{path}.{key}" if path else key
            if key in _SKIP_KEYS:
                result[key] = item
                continue
            if key.lower() in self._fields:
                result[key] = self._apply_field(item, child, out)
            else:
                result[key] = self._walk(item, child, out)
        return result

    def _apply_field(self, value: Any, path: str, out: list[Redaction]) -> Any:
        out.append(
            Redaction(
                field_path=path,
                strategy=self._strategy,
                reason="sensitive field name",
            )
        )
        if self._strategy is RedactionStrategy.DROP:
            return None
        if self._strategy is RedactionStrategy.HASH:
            return _hash(str(value))
        if self._strategy is RedactionStrategy.TOKENIZE:
            return "tok_" + _hash(str(value))[:12]
        return "***REDACTED***"

    def _scan_string(self, value: str, path: str, out: list[Redaction]) -> str:
        result = value
        for det in self._detectors:
            if not det.pattern.search(result):
                continue
            out.append(
                Redaction(
                    field_path=path,
                    strategy=RedactionStrategy.MASK,
                    reason=f"detector:{det.name}",
                )
            )
            result = det.pattern.sub(f"[REDACTED:{det.name}]", result)
        return result


def _hash(value: str) -> str:
    return "sha256:" + hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]
