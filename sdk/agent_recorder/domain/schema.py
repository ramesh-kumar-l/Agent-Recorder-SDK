"""Schema versioning for all persisted artifacts.

Every Trace carries ``schema_version``. Readers migrate forward only; a trace
written by an older SDK must remain readable by a newer one (additive rule).
See project-memory-bank/06-trace-model.md.
"""

from __future__ import annotations

# Current on-disk / on-the-wire schema version for Trace and Span.
SCHEMA_VERSION = "1.0"
