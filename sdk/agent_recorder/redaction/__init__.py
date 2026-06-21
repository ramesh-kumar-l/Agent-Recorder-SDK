"""Redaction: remove sensitive data before a trace is persisted."""

from agent_recorder.redaction.default_redactor import DefaultRedactor, NoopRedactor

__all__ = ["DefaultRedactor", "NoopRedactor"]
