"""Stdlib HTTP server + router for the read-only API (Phase 6).

Pure ``http.server`` to honour the zero-dependency rule (ADR-0001). Routing is
a small regex table over :data:`ROUTES`; dispatch maps the domain analysis
errors to 404 and guarantees the server never crashes on a bad request.
See project-memory-bank/13-api-contracts.md.
"""

from __future__ import annotations

import json
import logging
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, cast
from urllib.parse import parse_qs, urlparse

from agent_recorder.domain.errors import DiffError, RcaError, ReplayError
from agent_recorder.server.handlers import ROUTES, ApiContext, Handler, build_context

_log = logging.getLogger("agent_recorder.server")

_NOT_FOUND_ERRORS = (ReplayError, DiffError, RcaError)


def _compile(pattern: str) -> re.Pattern[str]:
    regex = re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", pattern)
    return re.compile("^" + regex + "$")


_COMPILED: list[tuple[re.Pattern[str], Handler]] = [
    (_compile(pattern), handler) for pattern, handler in ROUTES
]


class _RequestHandler(BaseHTTPRequestHandler):
    """Per-request handler; dispatches GET against the compiled route table."""

    server_version = "agent-recorder-api"

    @property
    def _context(self) -> ApiContext:
        return cast("_ApiServer", self.server).context

    def do_OPTIONS(self) -> None:  # noqa: N802 (http.server naming)
        self.send_response(204)
        self._cors_headers()
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802 (http.server naming)
        parsed = urlparse(self.path)
        query = {key: values[0] for key, values in parse_qs(parsed.query).items()}
        for regex, handler in _COMPILED:
            match = regex.match(parsed.path)
            if match is not None:
                self._dispatch(handler, match.groupdict(), query)
                return
        self._write(404, {"error": "not found", "path": parsed.path})

    def _dispatch(
        self, handler: Handler, params: dict[str, str], query: dict[str, str]
    ) -> None:
        try:
            status, body = handler(self._context, params, query)
        except _NOT_FOUND_ERRORS as exc:
            status, body = 404, {"error": str(exc)}
        except ValueError as exc:
            status, body = 400, {"error": str(exc)}
        except Exception:  # never crash the server on one bad request
            _log.exception("unhandled error in handler")
            status, body = 500, {"error": "internal server error"}
        self._write(status, body)

    def _write(self, status: int, body: dict[str, Any]) -> None:
        payload = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self._cors_headers()
        self.end_headers()
        self.wfile.write(payload)

    def _cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def log_message(self, fmt: str, *args: Any) -> None:  # quiet by default
        _log.debug("%s - %s", self.address_string(), fmt % args)


class _ApiServer(ThreadingHTTPServer):
    """Threading HTTP server carrying the shared :class:`ApiContext`."""

    daemon_threads = True

    def __init__(self, address: tuple[str, int], context: ApiContext) -> None:
        super().__init__(address, _RequestHandler)
        self.context = context


def create_server(
    path: str = ".agent-recorder", host: str = "127.0.0.1", port: int = 8787
) -> _ApiServer:
    """Build (but do not start) the API server over the given store path."""
    return _ApiServer((host, port), build_context(path))


def serve(
    path: str = ".agent-recorder", host: str = "127.0.0.1", port: int = 8787
) -> None:
    """Build and run the API server until interrupted."""
    server = create_server(path, host, port)
    bound_host, bound_port = server.server_address[:2]
    host_str = bound_host.decode() if isinstance(bound_host, bytes) else str(bound_host)
    url = f"http://{host_str}:{bound_port}"
    _log.info("agent-recorder API on %s", url)
    print(f"agent-recorder API on {url}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:  # pragma: no cover - manual stop
        pass
    finally:
        server.server_close()
