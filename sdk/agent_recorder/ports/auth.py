"""Authentication port (Phase 7).

An ``AuthProvider`` turns an opaque bearer token into a ``Principal`` (or
``None`` if the token is unknown). The default adapter is a static token map;
real deployments can bind OIDC/JWT behind the same port.
See project-memory-bank/10-security-model.md.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from agent_recorder.domain.rbac import Principal


@runtime_checkable
class AuthProvider(Protocol):
    """Resolve a credential into a principal."""

    def authenticate(self, token: str | None) -> Principal | None: ...
