"""``agent-recorder`` CLI.

Commands: ``list``, ``show``, ``export`` (Phase 1), ``replay`` (Phase 2),
``diff`` (Phase 3), ``snapshots``/``snapshot`` (Phase 4) and ``rca`` (Phase 5).
The CLI reads the local store directly; no server required.
See project-memory-bank/13-api-contracts.md.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from agent_recorder.application.config import (
    Config,
    build_diff_engine,
    build_rca_engine,
    build_recorder,
    build_replay_engine,
    build_snapshot_engine,
)
from agent_recorder.application.recorder import Recorder
from agent_recorder.domain.errors import DiffError, RcaError, ReplayError
from agent_recorder.domain.ids import TraceId
from agent_recorder.domain.replay import ReplayMode
from agent_recorder.serialization.diff_codec import diff_to_dict
from agent_recorder.serialization.json_codec import pretty_bytes, trace_to_dict
from agent_recorder.serialization.rca_codec import rca_to_dict
from agent_recorder.serialization.replay_codec import replay_to_dict
from agent_recorder.serialization.snapshot_codec import snapshot_to_dict


def _recorder(path: str) -> Recorder:
    return build_recorder(Config(path=path))


def _cmd_list(rec: Recorder, _args: argparse.Namespace) -> int:
    ids = rec.list_ids()
    if not ids:
        print("no traces found")
        return 0
    for trace_id in ids:
        trace = rec.get(trace_id)
        if trace is None:
            continue
        print(f"{trace_id}  {trace.status.value:9}  {trace.name}")
    return 0


def _cmd_show(rec: Recorder, args: argparse.Namespace) -> int:
    trace = rec.get(TraceId(args.trace_id))
    if trace is None:
        print(f"trace not found: {args.trace_id}", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(pretty_bytes(trace_to_dict(trace)))
    sys.stdout.write("\n")
    return 0


def _cmd_export(rec: Recorder, args: argparse.Namespace) -> int:
    data = rec.export_bytes(TraceId(args.trace_id), args.format)
    if data is None:
        print(f"trace not found: {args.trace_id}", file=sys.stderr)
        return 1
    if args.out:
        with open(args.out, "wb") as fh:
            fh.write(data)
        print(f"wrote {args.out}")
    else:
        sys.stdout.buffer.write(data)
        sys.stdout.write("\n")
    return 0


def _cmd_replay(_rec: Recorder, args: argparse.Namespace) -> int:
    engine = build_replay_engine(Config(path=args.path))
    try:
        session = engine.replay(TraceId(args.trace_id), ReplayMode(args.mode))
    except ReplayError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    sys.stdout.buffer.write(pretty_bytes(replay_to_dict(session)))
    sys.stdout.write("\n")
    return 0


def _cmd_diff(_rec: Recorder, args: argparse.Namespace) -> int:
    engine = build_diff_engine(Config(path=args.path))
    try:
        result = engine.diff(TraceId(args.left), TraceId(args.right))
    except DiffError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    sys.stdout.buffer.write(pretty_bytes(diff_to_dict(result)))
    sys.stdout.write("\n")
    return 0


def _cmd_rca(_rec: Recorder, args: argparse.Namespace) -> int:
    engine = build_rca_engine(Config(path=args.path))
    try:
        report = engine.analyze(TraceId(args.trace_id))
    except RcaError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    sys.stdout.buffer.write(pretty_bytes(rca_to_dict(report)))
    sys.stdout.write("\n")
    return 0


def _cmd_snapshots(_rec: Recorder, args: argparse.Namespace) -> int:
    engine = build_snapshot_engine(Config(path=args.path))
    ids = engine.list_ids()
    if not ids:
        print("no snapshots found")
        return 0
    for snapshot_id in ids:
        snap = engine.get(snapshot_id)
        if snap is None:
            continue
        scopes = ",".join(s.value for s in snap.populated_scopes) or "-"
        print(f"{snapshot_id}  {snap.scope:24}  [{scopes}]")
    return 0


def _cmd_snapshot_show(_rec: Recorder, args: argparse.Namespace) -> int:
    engine = build_snapshot_engine(Config(path=args.path))
    snap = engine.get(TraceId(args.snapshot_id))
    if snap is None:
        print(f"snapshot not found: {args.snapshot_id}", file=sys.stderr)
        return 1
    sys.stdout.buffer.write(pretty_bytes(snapshot_to_dict(snap)))
    sys.stdout.write("\n")
    return 0


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="agent-recorder",
        description="Record, inspect and export AI agent execution traces.",
    )
    parser.add_argument(
        "--path", default=".agent-recorder", help="trace store directory"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("list", help="list recorded traces (newest first)")

    show = sub.add_parser("show", help="print a trace as JSON")
    show.add_argument("trace_id")

    export = sub.add_parser("export", help="export a trace to a file or stdout")
    export.add_argument("trace_id")
    export.add_argument("--format", default="json", help="export format")
    export.add_argument("--out", help="output file (default: stdout)")

    replay = sub.add_parser("replay", help="replay a trace and print the session")
    replay.add_argument("trace_id")
    replay.add_argument(
        "--mode",
        default=ReplayMode.RECONSTRUCTIVE.value,
        choices=[m.value for m in ReplayMode],
        help="replay mode (default: reconstructive)",
    )

    diff = sub.add_parser("diff", help="diff two traces (baseline vs candidate)")
    diff.add_argument("left", help="baseline trace id")
    diff.add_argument("right", help="candidate trace id")

    rca = sub.add_parser("rca", help="explain why a trace ended as it did")
    rca.add_argument("trace_id")

    sub.add_parser("snapshots", help="list context snapshots (newest first)")

    snapshot = sub.add_parser("snapshot", help="print a context snapshot as JSON")
    snapshot.add_argument("snapshot_id")
    return parser


_COMMANDS = {
    "list": _cmd_list,
    "show": _cmd_show,
    "export": _cmd_export,
    "replay": _cmd_replay,
    "diff": _cmd_diff,
    "rca": _cmd_rca,
    "snapshots": _cmd_snapshots,
    "snapshot": _cmd_snapshot_show,
}


def main(argv: Sequence[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    rec = _recorder(args.path)
    return _COMMANDS[args.command](rec, args)


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
