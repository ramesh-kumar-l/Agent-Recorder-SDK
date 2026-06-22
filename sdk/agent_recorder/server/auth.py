"""HTTP auth primitives for the API boundary (Phase 7).

A ``Route`` binds an HTTP method + path pattern to a required permission and a
handler. ``extract_bearer`` pulls the token from an ``Authorization`` header.
A ``None`` permission marks a public route (e.g. health). See
adrs/0009-enterprise-rbac.md.
"""

from __future__ import annotations

from dataclasses import dataclass

from agent_recorder.domain.rbac import Permission
from agent_recorder.server.handlers import Handler


@dataclass(frozen=True, slots=True)
class Route:
    method: str
    pattern: str
    permission: Permission | None  # None => public (no auth/authz)
    action: str  # audit action label, e.g. "trace.erase"
    handler: Handler


def extract_bearer(authorization: str | None) -> str | None:
    """Return the bearer token from an ``Authorization`` header value, or None."""
    if not authorization:
        return None
    parts = authorization.split(None, 1)
    if len(parts) == 2 and parts[0].lower() == "bearer":
        return parts[1].strip() or None
    return None
