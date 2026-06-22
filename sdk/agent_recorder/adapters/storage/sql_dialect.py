"""SQL dialect deltas for ``SqlTraceStore`` (Phase 7).

The store logic is identical across backends; only two things differ between
sqlite (the test/dev backend) and Postgres (production): the parameter
placeholder and the binary column type. ``ON CONFLICT ... DO UPDATE`` and
``EXCLUDED`` are supported by both. See adrs/0009-enterprise-rbac.md.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Dialect:
    name: str
    placeholder: str  # "?" (sqlite) or "%s" (psycopg)
    blob_type: str  # "BLOB" (sqlite) or "BYTEA" (postgres)


SQLITE = Dialect("sqlite", "?", "BLOB")
POSTGRES = Dialect("postgres", "%s", "BYTEA")
