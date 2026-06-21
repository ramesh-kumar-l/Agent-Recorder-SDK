"""Redaction: field-name rules, value detectors, audit records, fail-closed."""

from __future__ import annotations

from agent_recorder.domain.value_objects import RedactionStrategy
from agent_recorder.redaction.default_redactor import DefaultRedactor, NoopRedactor


def test_sensitive_field_name_masked() -> None:
    result = DefaultRedactor().redact({"api_key": "super-secret-value"})
    assert result.payload["api_key"] == "***REDACTED***"
    assert any(r.field_path == "api_key" for r in result.redactions)


def test_email_detector_masks_substring() -> None:
    result = DefaultRedactor().redact({"note": "reach me at a@b.com please"})
    assert "a@b.com" not in result.payload["note"]
    assert "[REDACTED:email]" in result.payload["note"]


def test_nested_paths_recorded() -> None:
    payload = {"input": {"items": [{"password": "x"}]}}
    result = DefaultRedactor().redact(payload)
    assert result.payload["input"]["items"][0]["password"] == "***REDACTED***"
    assert result.redactions[0].field_path == "input.items[0].password"


def test_hash_strategy() -> None:
    redactor = DefaultRedactor(strategy=RedactionStrategy.HASH)
    result = redactor.redact({"secret": "abc"})
    assert result.payload["secret"].startswith("sha256:")


def test_from_rules_adds_custom_field_and_detector() -> None:
    redactor = DefaultRedactor.from_rules(["email", "user_id"])
    result = redactor.redact({"user_id": "u-123", "msg": "x@y.com"})
    assert result.payload["user_id"] == "***REDACTED***"
    assert "[REDACTED:email]" in result.payload["msg"]


def test_redactions_key_is_not_walked() -> None:
    payload = {"redactions": [{"field_path": "api_key", "x": 1}]}
    result = DefaultRedactor().redact(payload)
    assert result.payload["redactions"] == payload["redactions"]


def test_noop_redactor_changes_nothing() -> None:
    payload = {"api_key": "secret"}
    result = NoopRedactor().redact(payload)
    assert result.payload is payload
    assert result.redactions == ()
