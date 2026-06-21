"""Read-only HTTP API over the existing use cases (Phase 6).

Pure stdlib so the SDK stays zero-dependency (ADR-0001). Start it with
``python -m agent_recorder.server`` or programmatically via
:func:`create_server` / :func:`serve`.
"""

from __future__ import annotations

from agent_recorder.server.app import create_server, serve
from agent_recorder.server.handlers import ApiContext, build_context

__all__ = ["ApiContext", "build_context", "create_server", "serve"]
