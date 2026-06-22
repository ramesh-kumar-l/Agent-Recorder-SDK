"""StaticTokenAuthProvider: the default, zero-dependency AuthProvider.

Maps opaque bearer tokens to principals from configuration. Suitable for
single-team and CI use; OIDC/JWT can bind behind the same ``AuthProvider`` port
without touching callers. Tokens are compared in constant time to avoid leaking
length/prefix information. See project-memory-bank/10-security-model.md.
"""

from __future__ import annotations

import hmac

from agent_recorder.domain.rbac import Principal, role_by_name


class StaticTokenAuthProvider:
    """Resolve a bearer token to a configured ``Principal``."""

    def __init__(self, tokens: dict[str, Principal]) -> None:
        self._tokens = dict(tokens)

    def authenticate(self, token: str | None) -> Principal | None:
        if not token:
            return None
        for known, principal in self._tokens.items():
            if hmac.compare_digest(known, token):
                return principal
        return None

    @classmethod
    def from_spec(cls, spec: dict[str, dict[str, object]]) -> StaticTokenAuthProvider:
        """Build from ``{token: {"id": str, "roles": [role_name, ...]}}``."""
        tokens: dict[str, Principal] = {}
        for token, body in spec.items():
            principal_id = str(body.get("id", "user"))
            role_names = body.get("roles", [])
            if not isinstance(role_names, (list, tuple)):
                role_names = [role_names]
            roles = tuple(role_by_name(str(name)) for name in role_names)
            tokens[token] = Principal(id=principal_id, roles=roles)
        return cls(tokens)
