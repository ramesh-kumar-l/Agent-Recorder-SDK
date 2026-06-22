"""Metrics handler: serves /metrics in Prometheus text format (Phase 9).

The endpoint is public (no permission required), consistent with the Prometheus
convention of protecting it at the network layer rather than the application layer.
If no MetricsRegistry is configured, the endpoint returns an empty body with 200.
See adrs/0012-multi-tenant-saas.md.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from agent_recorder.server.handlers import ApiContext


def get_metrics(
    ctx: ApiContext, _params: dict[str, str], _query: dict[str, str]
) -> tuple[int, dict[str, Any]]:
    """Return Prometheus text metrics (200 always; empty body if metrics disabled)."""
    if ctx.metrics is None:
        return 200, {}
    text = ctx.metrics.render()
    # Return as a dict so the standard JSON writer doesn't touch it.
    # The app.py handler checks for "text/plain" content type and writes raw.
    return 200, {"_prometheus_text": text}
