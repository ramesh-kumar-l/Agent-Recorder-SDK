"""The tiny public surface: ``import agent_recorder as ar``.

Holds a process-global Recorder built lazily from the active Config. The goal is
<10-minute adoption: ``with ar.record(...)`` just works with zero setup.
See project-memory-bank/13-api-contracts.md.
"""

from __future__ import annotations

import functools
import json
import logging
from collections.abc import Callable, Iterable
from typing import Any, TypeVar

from agent_recorder.application.builders import ActiveTrace
from agent_recorder.application.config import (
    Config,
    build_diff_engine,
    build_rca_engine,
    build_recorder,
    build_replay_engine,
    build_snapshot_engine,
)
from agent_recorder.application.diff.engine import DiffEngine
from agent_recorder.application.rca.engine import RcaEngine
from agent_recorder.application.recorder import Recorder
from agent_recorder.application.replay.cursor import ReplayCursor
from agent_recorder.application.replay.engine import ReplayEngine
from agent_recorder.application.snapshot.engine import SnapshotEngine
from agent_recorder.domain.diff import TraceDiff
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.rca import RcaReport
from agent_recorder.domain.replay import ReplayMode, ReplaySession
from agent_recorder.domain.snapshot import (
    MemoryRef,
    PolicyRef,
    PromptContext,
    Snapshot,
    ToolSpec,
)
from agent_recorder.domain.trace import Trace

_log = logging.getLogger("agent_recorder")

_config = Config()
_recorder: Recorder | None = None
_replay_engine: ReplayEngine | None = None
_diff_engine: DiffEngine | None = None
_snapshot_engine: SnapshotEngine | None = None
_rca_engine: RcaEngine | None = None

F = TypeVar("F", bound=Callable[..., Any])


def configure(**kwargs: Any) -> None:
    """Update configuration and rebuild the global recorder.

    Accepts any field of :class:`Config` (store, path, redact, export, sampling,
    redaction_enabled). Call before recording.
    """
    global _config, _recorder, _replay_engine, _diff_engine
    global _snapshot_engine, _rca_engine
    for key, value in kwargs.items():
        if not hasattr(_config, key):
            raise TypeError(f"unknown configuration option: {key!r}")
        setattr(_config, key, value)
    _recorder = build_recorder(_config)
    _replay_engine = None  # rebuilt lazily against the new config
    _diff_engine = None  # rebuilt lazily against the new config
    _snapshot_engine = None  # rebuilt lazily against the new config
    _rca_engine = None  # rebuilt lazily against the new config


def get_recorder() -> Recorder:
    """Return the global recorder, building a default one on first use."""
    global _recorder
    if _recorder is None:
        _recorder = build_recorder(_config)
    return _recorder


def get_replay_engine() -> ReplayEngine:
    """Return the global replay engine, building one on first use."""
    global _replay_engine
    if _replay_engine is None:
        _replay_engine = build_replay_engine(_config)
    return _replay_engine


def get_diff_engine() -> DiffEngine:
    """Return the global diff engine, building one on first use."""
    global _diff_engine
    if _diff_engine is None:
        _diff_engine = build_diff_engine(_config)
    return _diff_engine


def get_snapshot_engine() -> SnapshotEngine:
    """Return the global snapshot engine, building one on first use."""
    global _snapshot_engine
    if _snapshot_engine is None:
        _snapshot_engine = build_snapshot_engine(_config)
    return _snapshot_engine


def get_rca_engine() -> RcaEngine:
    """Return the global RCA engine, building one on first use."""
    global _rca_engine
    if _rca_engine is None:
        _rca_engine = build_rca_engine(_config)
    return _rca_engine


def reset() -> None:
    """Reset configuration and engines to defaults (for tests)."""
    global _config, _recorder, _replay_engine, _diff_engine
    global _snapshot_engine, _rca_engine
    _config = Config()
    _recorder = None
    _replay_engine = None
    _diff_engine = None
    _snapshot_engine = None
    _rca_engine = None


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


def replay(
    trace_id: str, mode: str | ReplayMode = ReplayMode.RECONSTRUCTIVE
) -> ReplaySession:
    """Replay a stored trace, returning an immutable ReplaySession.

    ``mode`` defaults to deterministic reconstructive replay. Raises
    ``ReplayError`` if the trace is missing. See project-memory-bank/07-replay-model.md.
    """
    return get_replay_engine().replay(TraceId(trace_id), ReplayMode(mode))


def replay_cursor(
    trace_id: str, mode: str | ReplayMode = ReplayMode.RECONSTRUCTIVE
) -> ReplayCursor:
    """Replay a trace and return a step-through cursor (next/prev/goto/state)."""
    return ReplayCursor(replay(trace_id, mode))


def diff(left_trace_id: str, right_trace_id: str) -> TraceDiff:
    """Diff two stored traces, returning an immutable TraceDiff.

    The left trace is the baseline, the right the candidate. Raises
    ``DiffError`` if either is missing. See project-memory-bank/08-diff-model.md.
    """
    return get_diff_engine().diff(TraceId(left_trace_id), TraceId(right_trace_id))


def rca(trace_id: str) -> RcaReport:
    """Explain why a stored trace ended as it did, as an immutable RcaReport.

    Reconstructs the trace (replay-assisted) and reports the outcome, the
    decision path, the most likely root cause of any failure, and a list of
    findings. Raises ``RcaError`` if the trace is missing. See
    project-memory-bank/05-domain-model.md.
    """
    return get_rca_engine().analyze(TraceId(trace_id))


def snapshot(
    scope: str,
    *,
    prompt: PromptContext | None = None,
    memory_refs: Iterable[MemoryRef] | None = None,
    policy: PolicyRef | None = None,
    tools: Iterable[ToolSpec] | None = None,
    env: dict[str, Any] | None = None,
    trace_id: str | None = None,
) -> Snapshot:
    """Capture the agent's context state as an immutable, redacted Snapshot.

    ``scope`` labels the context being captured (e.g. ``"support-agent.run"``).
    Memory and policy are stored as references only — never SCP content. PII is
    redacted before persistence. See project-memory-bank/11-trust-boundaries.md.
    """
    return get_snapshot_engine().capture(
        scope,
        prompt=prompt,
        memory_refs=memory_refs or (),
        policy=policy,
        tools=tools or (),
        env=env,
        trace_id=None if trace_id is None else TraceId(trace_id),
    )


def get_snapshot(snapshot_id: str) -> Snapshot | None:
    return get_snapshot_engine().get(TraceId(snapshot_id))


def list_snapshots() -> list[TraceId]:
    return get_snapshot_engine().list_ids()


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
