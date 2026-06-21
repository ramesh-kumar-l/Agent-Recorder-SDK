"""Mutable capture builders that emit immutable domain objects.

``ActiveTrace`` and ``ActiveSpan`` are used only during capture. They keep the
hot path cheap (plain attribute writes, no copies) and, on seal/end, freeze
their state into immutable ``Trace``/``Span`` objects. Both work as context
managers so exceptions are recorded automatically.
See project-memory-bank/05-domain-model.md.
"""

from __future__ import annotations

import traceback
from types import TracebackType
from typing import TYPE_CHECKING, Any, Literal

from agent_recorder.domain.ids import SpanId, TraceId
from agent_recorder.domain.span import Event, Span, SpanKind
from agent_recorder.domain.value_objects import ErrorInfo, Status

if TYPE_CHECKING:
    from agent_recorder.application.recorder import Recorder


class ActiveSpan:
    """A span under construction."""

    def __init__(
        self,
        recorder: Recorder,
        trace: ActiveTrace,
        span_id: SpanId,
        kind: SpanKind,
        name: str,
        parent_span_id: SpanId | None,
        started_at: int,
    ) -> None:
        self._recorder = recorder
        self._trace = trace
        self.span_id = span_id
        self.kind = kind
        self.name = name
        self.parent_span_id = parent_span_id
        self.started_at = started_at
        self.status = Status.OK
        self.attributes: dict[str, Any] = {}
        self._events: list[Event] = []
        self._error: ErrorInfo | None = None
        self._ended = False
        self._frozen: Span | None = None

    def set(self, **attrs: Any) -> ActiveSpan:
        """Attach kind-specific attributes (e.g. provider, model, tool_name)."""
        self.attributes.update(attrs)
        return self

    def event(self, name: str, **data: Any) -> ActiveSpan:
        self._events.append(Event(ts=self._recorder.now_ns(), name=name, data=data))
        return self

    def set_error(self, exc: BaseException) -> ActiveSpan:
        self._error = _error_info(exc)
        self.status = Status.ERROR
        return self

    def end(self, status: Status | None = None) -> Span:
        """Freeze this span and register it on the trace. Idempotent."""
        if self._ended and self._frozen is not None:
            return self._frozen
        if status is not None:
            self.status = status
        span = Span(
            span_id=self.span_id,
            kind=self.kind,
            name=self.name,
            started_at=self.started_at,
            ended_at=self._recorder.now_ns(),
            parent_span_id=self.parent_span_id,
            status=self.status,
            attributes=self.attributes,
            events=tuple(self._events),
            error=self._error,
        )
        self._frozen = span
        self._ended = True
        self._trace._register_span(span)
        return span

    def __enter__(self) -> ActiveSpan:
        self._trace._push(self)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> Literal[False]:
        if exc is not None:
            self.set_error(exc)
        self.end()
        self._trace._pop(self)
        return False  # never suppress the host's exception


class ActiveTrace:
    """A trace under construction. Seals into an immutable Trace on exit."""

    def __init__(
        self,
        recorder: Recorder,
        trace_id: TraceId,
        name: str,
        started_at: int,
        sampled: bool,
    ) -> None:
        self._recorder = recorder
        self.trace_id = trace_id
        self.name = name
        self.started_at = started_at
        self._sampled = sampled
        self.status = Status.OK
        self.input: dict[str, Any] = {}
        self.output: dict[str, Any] = {}
        self.metadata: dict[str, Any] = {}
        self.attributes: dict[str, Any] = {}
        self._spans: list[Span] = []
        self._stack: list[ActiveSpan] = []
        self._sealed = False

    # -- authoring API ------------------------------------------------------

    def span(
        self,
        kind: str | SpanKind,
        name: str,
        *,
        parent: ActiveSpan | SpanId | None = None,
    ) -> ActiveSpan:
        parent_id = self._resolve_parent(parent)
        return ActiveSpan(
            recorder=self._recorder,
            trace=self,
            span_id=self._recorder.new_span_id(),
            kind=SpanKind(kind),
            name=name,
            parent_span_id=parent_id,
            started_at=self._recorder.now_ns(),
        )

    def set_input(self, **values: Any) -> ActiveTrace:
        self.input.update(values)
        return self

    def set_output(self, **values: Any) -> ActiveTrace:
        self.output.update(values)
        return self

    def set(self, **attributes: Any) -> ActiveTrace:
        self.attributes.update(attributes)
        return self

    def set_metadata(self, **values: Any) -> ActiveTrace:
        self.metadata.update(values)
        return self

    # -- context manager ----------------------------------------------------

    def __enter__(self) -> ActiveTrace:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> Literal[False]:
        if exc is not None:
            self.status = Status.ERROR
            err = _error_info(exc)
            self.attributes.setdefault(
                "error", {"type": err.type, "message": err.message, "stack": err.stack}
            )
        self.seal()
        return False

    def seal(self) -> TraceId:
        """Finalize capture: build, redact, persist and export. Idempotent."""
        if self._sealed:
            return self.trace_id
        self._sealed = True
        self._recorder.finalize(self)
        return self.trace_id

    # -- internals ----------------------------------------------------------

    def _register_span(self, span: Span) -> None:
        self._spans.append(span)

    def _push(self, span: ActiveSpan) -> None:
        self._stack.append(span)

    def _pop(self, span: ActiveSpan) -> None:
        if self._stack and self._stack[-1] is span:
            self._stack.pop()

    def _resolve_parent(
        self, parent: ActiveSpan | SpanId | None
    ) -> SpanId | None:
        if parent is None:
            return self._stack[-1].span_id if self._stack else None
        if isinstance(parent, ActiveSpan):
            return parent.span_id
        return parent

    @property
    def spans(self) -> list[Span]:
        return self._spans

    @property
    def sampled(self) -> bool:
        return self._sampled


def _error_info(exc: BaseException) -> ErrorInfo:
    return ErrorInfo(
        type=type(exc).__name__,
        message=str(exc),
        stack="".join(traceback.format_exception(type(exc), exc, exc.__traceback__)),
    )
