"""TenantId: validated tenant identifier (Phase 9).

A tenant ID is safe for use as a filesystem directory component and as an HTTP
header value. Rules: starts with alphanumeric, then alphanumeric/hyphen/underscore,
1–63 characters total.
"""

from __future__ import annotations

import re

TenantId = str  # alias for documentation; enforce via validate_tenant_id

_VALID = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_\-]{0,62}$")

DEFAULT_TENANT: TenantId = "default"


def validate_tenant_id(tenant_id: str) -> TenantId:
    """Return tenant_id unchanged, raise ValueError if invalid."""
    if not _VALID.match(tenant_id):
        raise ValueError(
            f"invalid tenant_id {tenant_id!r}: must be 1-63 chars, "
            "start with alphanumeric, then [a-zA-Z0-9_-]"
        )
    return tenant_id
