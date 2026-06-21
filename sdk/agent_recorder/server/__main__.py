"""``python -m agent_recorder.server`` entry point."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from agent_recorder.server.app import serve


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="agent-recorder-server",
        description="Serve the read-only agent-recorder HTTP API.",
    )
    parser.add_argument("--path", default=".agent-recorder", help="trace store directory")
    parser.add_argument("--host", default="127.0.0.1", help="bind host")
    parser.add_argument("--port", type=int, default=8787, help="bind port")
    args = parser.parse_args(argv)
    serve(path=args.path, host=args.host, port=args.port)
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
