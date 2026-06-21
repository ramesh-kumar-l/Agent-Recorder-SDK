"""CLI: list, show, export against a populated local store."""

from __future__ import annotations

from pathlib import Path

import pytest

from agent_recorder.adapters.storage.local_json_store import LocalJSONStore
from agent_recorder.cli.main import main
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.trace import Trace


def _seed(path: Path) -> TraceId:
    trace = Trace(
        trace_id=TraceId("01J0000000000000000000000A"),
        name="agent.run",
        started_at=0,
        ended_at=1,
    )
    LocalJSONStore(path).put(trace)
    return trace.trace_id


def test_list(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    trace_id = _seed(tmp_path)
    assert main(["--path", str(tmp_path), "list"]) == 0
    assert str(trace_id) in capsys.readouterr().out


def test_show(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    trace_id = _seed(tmp_path)
    assert main(["--path", str(tmp_path), "show", str(trace_id)]) == 0
    assert '"trace_id"' in capsys.readouterr().out


def test_show_missing_returns_1(tmp_path: Path) -> None:
    assert main(["--path", str(tmp_path), "show", "01J0000000000000000000000Z"]) == 1


def test_export_to_file(tmp_path: Path) -> None:
    trace_id = _seed(tmp_path)
    out = tmp_path / "out.json"
    assert main(
        ["--path", str(tmp_path), "export", str(trace_id), "--out", str(out)]
    ) == 0
    assert out.exists() and b'"trace_id"' in out.read_bytes()
