"""Tests for OtelExporter (Phase 8 — OTLP/HTTP JSON bridge)."""

from __future__ import annotations

import base64
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from typing import Any

from agent_recorder.adapters.export.otel_exporter import (
    OtelExporter,
    _build_otlp_payload,
    _otlp_attr,
    _otlp_kind,
    _otlp_status,
    _span_id_b64,
    _trace_id_b64,
)
from agent_recorder.adapters.system_clock import SystemClock
from agent_recorder.adapters.ulid_id_gen import UlidIdGen
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.trace import Trace
from agent_recorder.domain.value_objects import Status

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_trace(*, name: str = "otel-test", n_spans: int = 2) -> Trace:
    clock = SystemClock()
    id_gen = UlidIdGen(clock)
    tid = id_gen.new_trace_id()
    spans = []
    for i in range(n_spans):
        sid = id_gen.new_span_id()
        span = Span(
            span_id=sid,
            kind=SpanKind.LLM if i == 0 else SpanKind.TOOL,
            name=f"span-{i}",
            started_at=clock.now_ns(),
            ended_at=clock.now_ns() + 1_000_000,
            attributes={"model": "gpt-4", "count": i},
        )
        spans.append(span)
    return Trace(
        trace_id=tid,
        name=name,
        started_at=clock.now_ns(),
        ended_at=clock.now_ns() + 10_000_000,
        spans=tuple(spans),
    )


# ---------------------------------------------------------------------------
# _otlp_attr
# ---------------------------------------------------------------------------


def test_attr_bool() -> None:
    result = _otlp_attr("flag", True)
    assert result["value"] == {"boolValue": True}


def test_attr_int() -> None:
    result = _otlp_attr("count", 42)
    assert result["value"] == {"intValue": "42"}


def test_attr_float() -> None:
    result = _otlp_attr("score", 1.5)
    assert result["value"] == {"doubleValue": 1.5}


def test_attr_str() -> None:
    result = _otlp_attr("model", "gpt-4")
    assert result["value"] == {"stringValue": "gpt-4"}


# ---------------------------------------------------------------------------
# SpanKind and Status mapping
# ---------------------------------------------------------------------------


def test_kind_llm_maps_to_client() -> None:
    assert _otlp_kind(SpanKind.LLM) == 3  # CLIENT


def test_kind_tool_maps_to_client() -> None:
    assert _otlp_kind(SpanKind.TOOL) == 3


def test_kind_agent_maps_to_server() -> None:
    assert _otlp_kind(SpanKind.AGENT) == 5  # SERVER


def test_kind_decision_maps_to_internal() -> None:
    assert _otlp_kind(SpanKind.DECISION) == 1  # INTERNAL


def test_status_ok() -> None:
    assert _otlp_status(Status.OK) == 1


def test_status_error() -> None:
    assert _otlp_status(Status.ERROR) == 2


# ---------------------------------------------------------------------------
# ID conversion
# ---------------------------------------------------------------------------


def test_trace_id_b64_is_24_chars() -> None:
    clock = SystemClock()
    tid = UlidIdGen(clock).new_trace_id()
    b64 = _trace_id_b64(tid)
    assert len(base64.b64decode(b64)) == 16


def test_span_id_b64_is_12_chars() -> None:
    clock = SystemClock()
    sid = UlidIdGen(clock).new_span_id()
    b64 = _span_id_b64(sid)
    assert len(base64.b64decode(b64)) == 8


# ---------------------------------------------------------------------------
# Payload structure
# ---------------------------------------------------------------------------


def test_otlp_payload_structure() -> None:
    trace = _make_trace(n_spans=2)
    payload = _build_otlp_payload(trace, "my-service")
    rs = payload["resourceSpans"]
    assert len(rs) == 1
    resource = rs[0]["resource"]
    attr_keys = [a["key"] for a in resource["attributes"]]
    assert "service.name" in attr_keys
    scope_spans = rs[0]["scopeSpans"][0]
    assert scope_spans["scope"]["name"] == "agent_recorder"
    spans = scope_spans["spans"]
    assert len(spans) == 2


def test_otlp_span_has_required_fields() -> None:
    trace = _make_trace(n_spans=1)
    payload = _build_otlp_payload(trace, "svc")
    span = payload["resourceSpans"][0]["scopeSpans"][0]["spans"][0]
    required = (
        "traceId", "spanId", "name", "kind", "startTimeUnixNano", "endTimeUnixNano", "status"
    )
    for field in required:
        assert field in span, f"missing field: {field}"


def test_otlp_attributes_populated() -> None:
    trace = _make_trace(n_spans=1)
    payload = _build_otlp_payload(trace, "svc")
    span = payload["resourceSpans"][0]["scopeSpans"][0]["spans"][0]
    keys = [a["key"] for a in span["attributes"]]
    assert "model" in keys


def test_otlp_empty_spans() -> None:
    trace = _make_trace(n_spans=0)
    payload = _build_otlp_payload(trace, "svc")
    spans = payload["resourceSpans"][0]["scopeSpans"][0]["spans"]
    assert spans == []


# ---------------------------------------------------------------------------
# Live HTTP round-trip (stdlib HTTPServer as fake OTel collector)
# ---------------------------------------------------------------------------


_received: list[bytes] = []


class _FakeCollector(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        _received.append(body)
        self.send_response(200)
        self.end_headers()

    def log_message(self, *_: Any) -> None:
        pass  # silence request log


def test_otel_exporter_posts_to_collector() -> None:
    _received.clear()
    server = HTTPServer(("127.0.0.1", 0), _FakeCollector)
    port = server.server_address[1]
    t = Thread(target=server.handle_request, daemon=True)
    t.start()

    exporter = OtelExporter(endpoint=f"http://127.0.0.1:{port}/v1/traces", timeout=2.0)
    trace = _make_trace(n_spans=1)
    exporter.export(trace)
    t.join(timeout=3)
    server.server_close()

    assert len(_received) == 1
    payload = json.loads(_received[0])
    assert "resourceSpans" in payload


def test_otel_exporter_name() -> None:
    assert OtelExporter().name == "otlp-json"
