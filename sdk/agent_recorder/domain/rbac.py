"""RBAC primitives: permissions, roles, principals (Phase 7).

Pure, immutable value objects. A ``Principal`` carries roles; each ``Role``
grants a frozenset of ``Permission``. The application-layer ``Authorizer``
enforces them; the HTTP boundary authenticates a token into a ``Principal``.
See project-memory-bank/10-security-model.md and adrs/0009-enterprise-rbac.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from agent_recorder.domain.errors import ConfigurationError


class Permission(str, Enum):
    """A single capability a principal may be granted."""

    READ = "read"  # list/get traces and snapshots
    REPLAY = "replay"
    DIFF = "diff"
    RCA = "rca"
    EXPORT = "export"  # produce compliance exports
    ERASE = "erase"  # delete a trace (right-to-erasure)
    RETENTION = "retention"  # run retention sweeps
    ADMIN = "admin"  # superset: read the audit log, manage everything


@dataclass(frozen=True, slots=True)
class Role:
    """A named bundle of permissions. ``ADMIN`` implies every permission."""

    name: str
    permissions: frozenset[Permission]

    def grants(self, permission: Permission) -> bool:
        return Permission.ADMIN in self.permissions or permission in self.permissions


@dataclass(frozen=True, slots=True)
class Principal:
    """An authenticated actor with zero or more roles."""

    id: str
    roles: tuple[Role, ...] = ()

    def has(self, permission: Permission) -> bool:
        return any(role.grants(permission) for role in self.roles)


VIEWER = Role("viewer", frozenset({Permission.READ}))
ANALYST = Role(
    "analyst",
    frozenset(
        {
            Permission.READ,
            Permission.REPLAY,
            Permission.DIFF,
            Permission.RCA,
            Permission.EXPORT,
        }
    ),
)
ADMIN = Role("admin", frozenset({Permission.ADMIN}))

BUILTIN_ROLES: dict[str, Role] = {role.name: role for role in (VIEWER, ANALYST, ADMIN)}


def role_by_name(name: str) -> Role:
    """Resolve a built-in role by name, or raise ``ConfigurationError``."""
    try:
        return BUILTIN_ROLES[name]
    except KeyError:
        raise ConfigurationError(
            f"unknown role {name!r}; built-ins: {sorted(BUILTIN_ROLES)}"
        ) from None
