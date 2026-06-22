"""Authorizer: enforce that a principal holds a required permission (Phase 7).

Pure policy — no I/O. The HTTP boundary authenticates a token into a
``Principal`` first, then calls :meth:`require` per route. See
project-memory-bank/10-security-model.md.
"""

from __future__ import annotations

from agent_recorder.domain.errors import AuthorizationError
from agent_recorder.domain.rbac import Permission, Principal


class Authorizer:
    """Stateless permission check against a principal's roles."""

    def require(self, principal: Principal, permission: Permission) -> None:
        if not principal.has(permission):
            raise AuthorizationError(
                f"principal {principal.id!r} lacks permission {permission.value!r}"
            )
