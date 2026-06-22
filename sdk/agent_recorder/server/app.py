"""Stdlib HTTP server + router for the API (Phase 6 read API + Phase 7 RBAC).

Pure ``http.server`` to honour the zero-dependency rule (ADR-0001). Routing is
a small per-method regex table over :data:`ROUTE_TABLE`. Each request is
authenticated (bearer token -> principal), authorized against the route's
required permission, audited, and dispatched. Domain analysis errors map to
404, auth failures to 401/403, bad input to 400; the server never crashes on a
single bad request. See project-memory-bank/13-api-contracts.md.
"""

from __future__ import annotations

import json
import logging
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, cast

from agent_recorder.application.config import Config
from agent_recorder.domain.errors import (
    AuthorizationError,
    DiffError,
    RcaError,
    ReplayError,
)
from agent_recorder.domain.rbac import Principal
from agent_recorder.server.auth import Route, extract_bearer
from agent_recorder.server.handlers import ApiContext, build_context
from agent_recorder.server.routes import ROUTE_TABLE

_log = logging.getLogger("agent_recorder.server")

_NOT_FOUND_ERRORS = (ReplayError, DiffError, RcaError)


def _compile(pattern: str) -> re.Pattern[str]:
    regex = re.sub(r"\{(\w+)\}", r"(?P<\1>[^/]+)", pattern)
    return re.compile("^" + regex + "$")


# method -> list of (compiled pattern, route)
_BY_METHOD: dict[str, list[tuple[re.Pattern[str], Route]]] = {}
for _route in ROUTE_TABLE:
    _BY_METHOD.setdefault(_route.method, []).append((_compile(_route.pattern), _route))


class _RequestHandler(BaseHTTPRequestHandler):
    """Per-request handler: authenticate, authorize, audit, dispatch."""

    server_version = "agent-recorder-api"

    @property
    def _context(self) -> ApiContext:
        return cast("_ApiServer", self.server).context

    def do_OPTIONS(self) -> None:  # noqa: N802 (http.server naming)
        self.send_response(204)
        self._cors_headers()
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802
        self._handle("GET")

    def do_POST(self) -> None:  # noqa: N802
        self._drain_body()
        self._handle("POST")

    def do_DELETE(self) -> None:  # noqa: N802
        self._handle("DELETE")

    def _handle(self, method: str) -> None:
        from urllib.parse import parse_qs, urlparse

        parsed = urlparse(self.path)
        query = {key: values[0] for key, values in parse_qs(parsed.query).items()}
        for regex, route in _BY_METHOD.get(method, []):
            match = regex.match(parsed.path)
            if match is not None:
                self._dispatch(route, match.groupdict(), query)
                return
        self._write(404, {"error": "not found", "path": parsed.path})

    def _dispatch(
        self, route: Route, params: dict[str, str], query: dict[str, str]
    ) -> None:
        ctx = self._context
        resource = params.get("id", "*")
        auth = self._authenticate(ctx, route)
        if isinstance(auth, tuple):  # authentication failed -> (status, body)
            self._audit(ctx, route, resource, "unknown", "deny")
            self._write(*auth)
            return
        principal = auth
        try:
            if route.permission is not None:
                ctx.authorizer.require(principal, route.permission)
            status, body = route.handler(ctx, params, query)
            outcome = "ok" if status < 400 else "error"
        except AuthorizationError as exc:
            status, body, outcome = 403, {"error": str(exc)}, "deny"
        except _NOT_FOUND_ERRORS as exc:
            status, body, outcome = 404, {"error": str(exc)}, "error"
        except ValueError as exc:
            status, body, outcome = 400, {"error": str(exc)}, "error"
        except Exception:  # never crash the server on one bad request
            _log.exception("unhandled error in handler")
            status, body, outcome = 500, {"error": "internal server error"}, "error"
        self._audit(ctx, route, resource, principal.id, outcome)
        self._write(status, body)

    def _authenticate(
        self, ctx: ApiContext, route: Route
    ) -> Principal | tuple[int, dict[str, Any]]:
        if route.permission is None or not ctx.require_auth:
            return ctx.anonymous
        token = extract_bearer(self.headers.get("Authorization"))
        principal = ctx.auth_provider.authenticate(token)
        if principal is None:
            return 401, {"error": "authentication required"}
        return principal

    def _audit(
        self,
        ctx: ApiContext,
        route: Route,
        resource: str,
        principal_id: str,
        outcome: str,
    ) -> None:
        if route.permission is None:  # public routes (health) are not audited
            return
        ctx.audit_logger.record(
            principal_id=principal_id,
            action=route.action,
            resource=resource,
            outcome=outcome,
            method=route.method,
        )

    def _drain_body(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        if length > 0:
            self.rfile.read(length)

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
        self.send_header("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

    def log_message(self, fmt: str, *args: Any) -> None:  # quiet by default
        _log.debug("%s - %s", self.address_string(), fmt % args)


class _ApiServer(ThreadingHTTPServer):
    """Threading HTTP server carrying the shared :class:`ApiContext`."""

    daemon_threads = True

    def __init__(self, address: tuple[str, int], context: ApiContext) -> None:
        super().__init__(address, _RequestHandler)
        self.context = context


def create_server(
    path: str = ".agent-recorder",
    host: str = "127.0.0.1",
    port: int = 8787,
    *,
    config: Config | None = None,
) -> _ApiServer:
    """Build (but do not start) the API server over the given store path."""
    return _ApiServer((host, port), build_context(path, config))


def serve(
    path: str = ".agent-recorder",
    host: str = "127.0.0.1",
    port: int = 8787,
    *,
    config: Config | None = None,
) -> None:
    """Build and run the API server until interrupted."""
    server = create_server(path, host, port, config=config)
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
