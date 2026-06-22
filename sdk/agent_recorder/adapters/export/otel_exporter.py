"""OtelExporter: bridge from Agent Recorder traces to OTLP/HTTP JSON (Phase 8).

Converts ``Trace`` + ``Span`` objects to the OTLP ExportTraceServiceRequest
JSON format and POSTs them to an OpenTelemetry collector endpoint via
``urllib.request`` — **no third-party dependencies required**.

ULID trace/span IDs are mapped to OTel's 128-bit / 64-bit IDs via the first
16 / 8 bytes of their SHA-256 digest (unique, stable, deterministic).

SpanKind mapping:
  llm / tool / retrieval  →  CLIENT (3)
  agent                   →  SERVER (5)
  decision / memory / custom  →  INTERNAL (1)

OTel status mapping:
  Status.OK    → STATUS_CODE_OK    (1)
  Status.ERROR → STATUS_CODE_ERROR (2)
  others       → STATUS_CODE_UNSET (0)

See adrs/0011-performance-scale.md.
"""

from __future__ import annotations

import base64
import hashlib
import json
import urllib.request
from typing import Any

from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.trace import Trace
from agent_recorder.domain.value_objects import Status

_DEFAULT_ENDPOINT = "http://localhost:4318/v1/traces"
_DEFAULT_SERVICE = "agent-recorder"
_DEFAULT_TIMEOUT = 5.0

# OTel SpanKind constants
_KIND_INTERNAL = 1
_KIND_SERVER = 5
_KIND_CLIENT = 3

_CLIENT_KINDS = {SpanKind.LLM, SpanKind.TOOL, SpanKind.RETRIEVAL}

# OTel StatusCode constants
_STATUS_UNSET = 0
_STATUS_OK = 1
_STATUS_ERROR = 2


class OtelExporter:
    """Exports traces to an OTel collector via OTLP/HTTP JSON (stdlib only)."""

    @property
    def name(self) -> str:
        return "otlp-json"

    def __init__(
        self,
        *,
        endpoint: str = _DEFAULT_ENDPOINT,
        service_name: str = _DEFAULT_SERVICE,
        timeout: float = _DEFAULT_TIMEOUT,
        headers: dict[str, str] | None = None,
    ) -> None:
        self._endpoint = endpoint
        self._service_name = service_name
        self._timeout = timeout
        self._headers: dict[str, str] = headers or {}

    def export(self, trace: Trace) -> bytes:
        """Convert *trace* to OTLP JSON and POST to the collector endpoint."""
        payload = _build_otlp_payload(trace, self._service_name)
        data = json.dumps(payload, separators=(",", ":")).encode()
        req_headers = {"Content-Type": "application/json", **self._headers}
        req = urllib.request.Request(
            self._endpoint, data=data, headers=req_headers, method="POST"
        )
        with urllib.request.urlopen(req, timeout=self._timeout) as resp:
            return resp.read()  # type: ignore[no-any-return]


# ---------------------------------------------------------------------------
# OTLP/JSON payload builders
# ---------------------------------------------------------------------------


def _trace_id_b64(trace_id: TraceId) -> str:
    digest = hashlib.sha256(str(trace_id).encode()).digest()[:16]
    return base64.b64encode(digest).decode()


def _span_id_b64(span_id: SpanId) -> str:
    digest = hashlib.sha256(str(span_id).encode()).digest()[:8]
    return base64.b64encode(digest).decode()


def _otlp_kind(kind: SpanKind) -> int:
    if kind in _CLIENT_KINDS:
        return _KIND_CLIENT
    if kind is SpanKind.AGENT:
        return _KIND_SERVER
    return _KIND_INTERNAL


def _otlp_status(status: Status) -> int:
    if status is Status.OK:
        return _STATUS_OK
    if status is Status.ERROR:
        return _STATUS_ERROR
    return _STATUS_UNSET


def _otlp_attr(key: str, value: Any) -> dict[str, Any]:
    if isinstance(value, bool):
        return {"key": key, "value": {"boolValue": value}}
    if isinstance(value, int):
        return {"key": key, "value": {"intValue": str(value)}}
    if isinstance(value, float):
        return {"key": key, "value": {"doubleValue": value}}
    return {"key": key, "value": {"stringValue": str(value)}}


def _span_to_otlp(span: Span, trace_id_b64: str) -> dict[str, Any]:
    attrs = [_otlp_attr(k, v) for k, v in span.attributes.items()]
    result: dict[str, Any] = {
        "traceId": trace_id_b64,
        "spanId": _span_id_b64(span.span_id),
        "name": span.name,
        "kind": _otlp_kind(span.kind),
        "startTimeUnixNano": str(span.started_at),
        "endTimeUnixNano": str(span.ended_at or span.started_at),
        "attributes": attrs,
        "status": {"code": _otlp_status(span.status)},
    }
    if span.parent_span_id is not None:
        result["parentSpanId"] = _span_id_b64(span.parent_span_id)
    if span.error is not None:
        result["status"]["message"] = span.error.message
    return result


def _build_otlp_payload(trace: Trace, service_name: str) -> dict[str, Any]:
    tid_b64 = _trace_id_b64(trace.trace_id)
    resource_attrs = [
        {"key": "service.name", "value": {"stringValue": service_name}},
        {"key": "agent_recorder.trace_id", "value": {"stringValue": str(trace.trace_id)}},
        {"key": "agent_recorder.trace_name", "value": {"stringValue": trace.name}},
    ]
    spans = [_span_to_otlp(s, tid_b64) for s in trace.spans]
    return {
        "resourceSpans": [
            {
                "resource": {"attributes": resource_attrs},
                "scopeSpans": [
                    {
                        "scope": {"name": "agent_recorder", "version": "0.1.0"},
                        "spans": spans,
                    }
                ],
            }
        ]
    }
