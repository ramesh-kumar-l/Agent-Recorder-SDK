"""The tiny public surface: ``import agent_recorder as ar``.

Holds a process-global Recorder built lazily from the active Config. The goal is
<10-minute adoption: ``with ar.record(...)`` just works with zero setup.
See project-memory-bank/13-api-contracts.md.
"""

from __future__ import annotations

import functools
import json
import logging
from collections.abc import Callable
from typing import Any, TypeVar

from agent_recorder.application.builders import ActiveTrace
from agent_recorder.application.config import Config, build_recorder
from agent_recorder.application.recorder import Recorder
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.trace import Trace

_log = logging.getLogger("agent_recorder")

_config = Config()
_recorder: Recorder | None = None

F = TypeVar("F", bound=Callable[..., Any])


def configure(**kwargs: Any) -> None:
    """Update configuration and rebuild the global recorder.

    Accepts any field of :class:`Config` (store, path, redact, export, sampling,
    redaction_enabled). Call before recording.
    """
    global _config, _recorder
    for key, value in kwargs.items():
        if not hasattr(_config, key):
            raise TypeError(f"unknown configuration option: {key!r}")
        setattr(_config, key, value)
    _recorder = build_recorder(_config)


def get_recorder() -> Recorder:
    """Return the global recorder, building a default one on first use."""
    global _recorder
    if _recorder is None:
        _recorder = build_recorder(_config)
    return _recorder


def reset() -> None:
    """Reset configuration and recorder to defaults (mainly for tests)."""
    global _config, _recorder
    _config = Config()
    _recorder = None


def record(name: str, *, input: dict[str, Any] | None = None, **metadata: Any) -> ActiveTrace:
    """Begin recording an execution. Use as a context manager."""
    return get_recorder().record(name, input=input, **metadata)


def record_fn(name: str | None = None) -> Callable[[F], F]:
    """Decorator: record each call of the wrapped function as a trace."""

    def decorator(func: F) -> F:
        trace_name = str(name or getattr(func, "__qualname__", "anonymous"))

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            with record(trace_name) as trace:
                trace.set_input(
                    args=[_json_safe(a) for a in args],
                    kwargs={k: _json_safe(v) for k, v in kwargs.items()},
                )
                result = func(*args, **kwargs)
                trace.set_output(result=_json_safe(result))
                return result

        return wrapper  # type: ignore[return-value]

    return decorator


def instrument(target: str) -> None:
    """Vendor auto-instrumentation (openai/anthropic/...).

    Not available in Phase 1. This is a safe no-op that logs a warning so it
    never breaks a host that calls it early; real patching lands in a later
    phase. See project-memory-bank/13-api-contracts.md.
    """
    _log.warning(
        "agent-recorder: instrument(%r) is not available yet; "
        "use ar.record(...) to capture spans manually.",
        target,
    )


def get_trace(trace_id: str) -> Trace | None:
    return get_recorder().get(TraceId(trace_id))


def list_traces() -> list[TraceId]:
    return get_recorder().list_ids()


def export(trace_id: str, fmt: str = "json") -> bytes | None:
    return get_recorder().export_bytes(TraceId(trace_id), fmt)


def _json_safe(value: Any) -> Any:
    """Coerce a value to something JSON-serializable, falling back to repr."""
    try:
        json.dumps(value)
        return value
    except (TypeError, ValueError):
        return repr(value)
