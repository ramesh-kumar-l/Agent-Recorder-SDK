"""Typed error hierarchy.

The SDK never crashes the host agent: capture-path failures are caught and
degraded to warnings (see api/facade.py). These types let callers and adapters
distinguish failure modes when they *do* want to handle them explicitly.
See project-memory-bank/13-api-contracts.md.
"""

from __future__ import annotations


class RecorderError(Exception):
    """Base class for all Agent Recorder errors."""


class ConfigurationError(RecorderError):
    """Invalid or inconsistent configuration."""


class StorageError(RecorderError):
    """A storage adapter failed to read or write a trace/blob."""


class SerializationError(RecorderError):
    """A trace could not be encoded to or decoded from its wire format."""


class RedactionError(RecorderError):
    """The redaction pipeline failed. Treated as fail-closed for safety."""


class ReplayError(RecorderError):
    """A replay could not be produced (e.g. source trace missing or mode
    unsupported). Raised by the ReplayEngine — replay is an explicit analysis
    operation, not on the capture hot path, so it surfaces failures."""


class DiffError(RecorderError):
    """A diff could not be produced (e.g. one of the source traces is missing).
    Raised by the DiffEngine — diffing is an explicit analysis operation, not on
    the capture hot path, so it surfaces failures."""


class RcaError(RecorderError):
    """A root cause analysis could not be produced (e.g. the source trace is
    missing). Raised by the RcaEngine — RCA is an explicit analysis operation,
    not on the capture hot path, so it surfaces failures."""


class AuthenticationError(RecorderError):
    """A request could not be authenticated (missing or invalid credentials).
    Maps to HTTP 401 at the API boundary. Phase 7 (RBAC)."""


class AuthorizationError(RecorderError):
    """An authenticated principal lacks the permission a route requires.
    Maps to HTTP 403 at the API boundary. Phase 7 (RBAC)."""


class EncryptionError(RecorderError):
    """Encrypting or decrypting a record at rest failed. Phase 7."""


class DependencyError(ConfigurationError):
    """An optional backend (postgres/s3/encryption) was selected but its extra
    is not installed. The message names the extra to `pip install`. Phase 7."""
