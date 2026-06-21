"""Recorder: the RecordExecution use case.

Orchestrates ports to turn a finished ``ActiveTrace`` into a redacted,
persisted, exported immutable ``Trace``. The capture path NEVER raises into the
host agent: finalize failures are caught and reported through ``on_error``
(default: a logger warning). See project-memory-bank/13-api-contracts.md.
"""

from __future__ import annotations

import contextlib
import logging
import random
from collections.abc import Callable, Sequence
from typing import Any

from agent_recorder.application.builders import ActiveTrace
from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import Span, SpanKind
from agent_recorder.domain.trace import Totals, Trace
from agent_recorder.domain.value_objects import Cost, Status, TokenUsage
from agent_recorder.ports.clock import Clock
from agent_recorder.ports.exporter import Exporter
from agent_recorder.ports.id_gen import IdGen
from agent_recorder.ports.redactor import Redactor
from agent_recorder.ports.store import TraceStore
from agent_recorder.serialization.json_codec import trace_from_dict, trace_to_dict

_log = logging.getLogger("agent_recorder")

ErrorHook = Callable[[str, BaseException], None]


def _default_on_error(stage: str, exc: BaseException) -> None:
    _log.warning("agent-recorder: capture %s failed: %s", stage, exc)


class Recorder:
    """Records agent executions through the configured ports."""

    def __init__(
        self,
        *,
        clock: Clock,
        id_gen: IdGen,
        store: TraceStore,
        redactor: Redactor,
        exporters: Sequence[Exporter] = (),
        sampling: float = 1.0,
        rng: random.Random | None = None,
        on_error: ErrorHook = _default_on_error,
    ) -> None:
        self._clock = clock
        self._id_gen = id_gen
        self._store = store
        self._redactor = redactor
        self._exporters = list(exporters)
        self._sampling = max(0.0, min(1.0, sampling))
        self._rng = rng or random.Random()
        self._on_error = on_error
        self._last_export: dict[str, bytes] = {}

    # -- capture API --------------------------------------------------------

    def record(
        self, name: str, *, input: dict[str, Any] | None = None, **metadata: Any
    ) -> ActiveTrace:
        """Begin recording an execution. Returns a context manager."""
        trace = ActiveTrace(
            recorder=self,
            trace_id=self._id_gen.new_trace_id(),
            name=name,
            started_at=self._clock.now_ns(),
            sampled=self._rng.random() < self._sampling,
        )
        if input:
            trace.input.update(input)
        if metadata:
            trace.metadata.update(metadata)
        return trace

    def now_ns(self) -> int:
        return self._clock.now_ns()

    def new_span_id(self) -> SpanId:
        return self._id_gen.new_span_id()

    # -- finalize -----------------------------------------------------------

    def finalize(self, active: ActiveTrace) -> None:
        """Build, redact, persist and export. Swallows all failures."""
        # Sampling: always keep error traces regardless of the sample decision.
        if not active.sampled and active.status is Status.OK:
            return
        try:
            trace = self._build(active)
            trace = self._redact(trace)
            self._store.put(trace)
            self._export(trace)
        except Exception as exc:  # never crash the host agent
            self._on_error("finalize", exc)

    def _build(self, active: ActiveTrace) -> Trace:
        ended = self._clock.now_ns()
        spans = tuple(active.spans)
        return Trace(
            trace_id=active.trace_id,
            name=active.name,
            started_at=active.started_at,
            ended_at=ended,
            status=active.status,
            input=active.input,
            output=active.output,
            metadata=active.metadata,
            attributes=active.attributes,
            spans=spans,
            totals=_compute_totals(spans, active.started_at, ended),
        )

    def _redact(self, trace: Trace) -> Trace:
        payload = trace_to_dict(trace)
        result = self._redactor.redact(payload)
        redacted = result.payload
        redacted["redactions"] = [
            {"field_path": r.field_path, "strategy": r.strategy.value, "reason": r.reason}
            for r in result.redactions
        ]
        return trace_from_dict(redacted)

    def _export(self, trace: Trace) -> None:
        for exporter in self._exporters:
            try:
                self._last_export[exporter.name] = exporter.export(trace)
            except Exception as exc:
                self._on_error(f"export[{exporter.name}]", exc)

    # -- read-through -------------------------------------------------------

    def get(self, trace_id: TraceId) -> Trace | None:
        return self._store.get(trace_id)

    def list_ids(self) -> list[TraceId]:
        return self._store.list_ids()

    def export_bytes(self, trace_id: TraceId, fmt: str = "json") -> bytes | None:
        trace = self._store.get(trace_id)
        if trace is None:
            return None
        for exporter in self._exporters:
            if exporter.name == fmt:
                return exporter.export(trace)
        raise ValueError(f"no exporter registered for format {fmt!r}")


def _compute_totals(spans: tuple[Span, ...], started: int, ended: int) -> Totals:
    tokens = TokenUsage()
    cost: Cost | None = None
    for span in spans:
        if span.kind is not SpanKind.LLM:
            continue
        tokens = tokens + _read_tokens(span.attributes.get("token_usage"))
        span_cost = _read_cost(span.attributes.get("cost"))
        if span_cost is None:
            continue
        with contextlib.suppress(ValueError):  # mixed currencies: keep the first
            cost = span_cost if cost is None else cost + span_cost
    return Totals(
        tokens=tokens,
        cost=cost or Cost(amount=0.0),
        duration_ms=(ended - started) / 1_000_000,
    )


def _read_tokens(raw: Any) -> TokenUsage:
    if not isinstance(raw, dict):
        return TokenUsage()
    return TokenUsage(
        prompt=int(raw.get("prompt", 0)),
        completion=int(raw.get("completion", 0)),
        total=int(raw.get("total", 0)),
    )


def _read_cost(raw: Any) -> Cost | None:
    if not isinstance(raw, dict):
        return None
    return Cost(
        amount=float(raw.get("amount", 0.0)),
        currency=raw.get("currency", "USD"),
        source=raw.get("source", "unknown"),
    )
