"""Tests for MetricsRegistry (Phase 9)."""

from __future__ import annotations

import threading

from agent_recorder.adapters.metrics.registry import MetricsRegistry, _metric_line

# ---------------------------------------------------------------------------
# _metric_line helper
# ---------------------------------------------------------------------------


def test_metric_line_no_labels() -> None:
    assert _metric_line("foo_total", (), 42.0) == "foo_total 42"


def test_metric_line_with_labels() -> None:
    label_key = (("method", "GET"), ("status", "200"))
    line = _metric_line("requests_total", label_key, 7.0)
    assert line == 'requests_total{method="GET",status="200"} 7'


# ---------------------------------------------------------------------------
# MetricsRegistry counters
# ---------------------------------------------------------------------------


def test_counter_starts_at_zero() -> None:
    reg = MetricsRegistry()
    assert reg.get_counter("missing") == 0.0


def test_increment_counter() -> None:
    reg = MetricsRegistry()
    reg.increment("hits")
    reg.increment("hits")
    assert reg.get_counter("hits") == 2.0


def test_increment_with_labels() -> None:
    reg = MetricsRegistry()
    reg.increment("req", {"method": "GET", "status": "200"})
    reg.increment("req", {"method": "GET", "status": "200"})
    reg.increment("req", {"method": "POST", "status": "201"})
    assert reg.get_counter("req", {"method": "GET", "status": "200"}) == 2.0
    assert reg.get_counter("req", {"method": "POST", "status": "201"}) == 1.0
    assert reg.get_counter("req", {"method": "DELETE", "status": "404"}) == 0.0


def test_increment_custom_amount() -> None:
    reg = MetricsRegistry()
    reg.increment("bytes", amount=1024.0)
    assert reg.get_counter("bytes") == 1024.0


# ---------------------------------------------------------------------------
# MetricsRegistry gauges
# ---------------------------------------------------------------------------


def test_gauge_starts_at_zero() -> None:
    reg = MetricsRegistry()
    assert reg.get_gauge("missing_gauge") == 0.0


def test_set_gauge() -> None:
    reg = MetricsRegistry()
    reg.set_gauge("pool_size", 4.0)
    assert reg.get_gauge("pool_size") == 4.0
    reg.set_gauge("pool_size", 2.0)
    assert reg.get_gauge("pool_size") == 2.0


# ---------------------------------------------------------------------------
# Prometheus text rendering
# ---------------------------------------------------------------------------


def test_render_empty() -> None:
    reg = MetricsRegistry()
    assert reg.render() == ""


def test_render_counter_includes_type_line() -> None:
    reg = MetricsRegistry()
    reg.increment("hits_total", description="Total hits")
    text = reg.render()
    assert "# TYPE hits_total counter" in text
    assert "# HELP hits_total Total hits" in text
    assert "hits_total 1" in text


def test_render_gauge_includes_type_line() -> None:
    reg = MetricsRegistry()
    reg.set_gauge("pool_available", 3.0, description="Pool connections available")
    text = reg.render()
    assert "# TYPE pool_available gauge" in text
    assert "pool_available 3" in text


def test_render_labelled_counter() -> None:
    reg = MetricsRegistry()
    reg.increment("requests_total", {"method": "GET", "status": "200"})
    text = reg.render()
    assert 'requests_total{method="GET",status="200"} 1' in text


def test_render_multiple_series() -> None:
    reg = MetricsRegistry()
    reg.increment("req", {"status": "200"}, amount=10.0)
    reg.increment("req", {"status": "500"}, amount=2.0)
    text = reg.render()
    assert 'req{status="200"} 10' in text
    assert 'req{status="500"} 2' in text


def test_render_ends_with_newline() -> None:
    reg = MetricsRegistry()
    reg.increment("x")
    assert reg.render().endswith("\n")


# ---------------------------------------------------------------------------
# Thread safety
# ---------------------------------------------------------------------------


def test_concurrent_increments() -> None:
    reg = MetricsRegistry()
    N = 200

    def worker() -> None:
        for _ in range(N):
            reg.increment("counter")

    threads = [threading.Thread(target=worker) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert reg.get_counter("counter") == 10 * N
