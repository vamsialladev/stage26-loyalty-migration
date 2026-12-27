"""The local app: versioned JSON API and pages, on localhost only. Every rule that matters is checked here."""

from __future__ import annotations

import json
import socket
import threading
import time
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from meridian import __version__, paths
from meridian.core import scenario
from meridian.core.approvals import AccessError, Identity, UnknownIdentity
from meridian.core.db import Database
from meridian.core.events import ActionKeyConflict
from meridian.stages import s26_pipeline
from meridian.stages.shared import InvalidRequest, InvalidState, NotFound, identify
from meridian.web import stage26

STATIC = Path(__file__).parent / "static"
TYPES = {"app.css": "text/css; charset=utf-8", "app.js": "text/javascript; charset=utf-8"}
MAX_BODY = 32_768
CSP = ("default-src 'none'; style-src 'self'; script-src 'self'; img-src 'self' data:; connect-src 'self'; "
       "form-action 'self'; base-uri 'none'; frame-ancestors 'none'")


class App:
    """Everything the handler needs. One per server, shared by its threads."""

    def __init__(self, db: Database):
        self.db = db
        self.write_lock = threading.Lock()
        stage26.attach(self)


STATUS = ((UnknownIdentity, 401, "unknown_identity"), (AccessError, 403, "not_allowed"), (NotFound, 404, "not_found"),
          (ActionKeyConflict, 409, "action_key_conflict"), (InvalidState, 409, "invalid_state"),
          (scenario.ScenarioError, 400, "invalid_scenario"), (ValueError, 400, "invalid_request"))


def explain(exc: Exception) -> tuple[int, str, str]:
    for kind, status, code in STATUS:
        if isinstance(exc, kind):
            return status, code, str(exc.args[0]) if exc.args else code
    return 500, "server_error", "Something went wrong here. Nothing was saved. Try again."


class Handler(BaseHTTPRequestHandler):
    server_version = "Meridian"
    sys_version = ""
    protocol_version = "HTTP/1.1"
    timeout = 30
    app: App
    unread = False

    def log_message(self, *args: Any) -> None:
        """Quiet by default: request lines can carry record IDs."""

    def _send(self, status: int, content: bytes, ctype: str, headers: dict[str, str] | None = None) -> None:
        self.send_response(status)
        for k, v in {"Content-Type": ctype, "Content-Length": str(len(content)), "Content-Security-Policy": CSP,
                     "X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin",
                     "Cache-Control": "no-store", **(headers or {})}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(content)

    def _json(self, status: int, body: dict[str, Any]) -> None:
        self._send(status, json.dumps(body, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _html(self, status: int, text: str, who: Identity | None = None) -> None:
        """The page says who you are viewing as, so its cookie must say the same, or the first form would fail."""
        cookie = {"Set-Cookie": f"persona={who.user_id}; Path=/; HttpOnly; SameSite=Strict"} if who else None
        self._send(status, text.encode("utf-8"), "text/html; charset=utf-8", cookie)

    def _cookie_user(self) -> str | None:
        try:
            jar = SimpleCookie(self.headers.get("Cookie", ""))
        except Exception:  # noqa: BLE001  a malformed cookie is the same as none
            return None
        return jar["persona"].value if "persona" in jar else None

    def _local(self) -> bool:
        """Only this computer, and only by name: stops another site from reaching the app through DNS tricks."""
        port = self.server.server_address[1]
        hosts = {f"{h}:{port}" for h in ("localhost", "127.0.0.1")}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origin is None or origin in {f"http://{h}" for h in hosts})

    def _body(self) -> bytes:
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError as exc:
            raise InvalidRequest("bad Content-Length") from exc
        if not 0 <= size <= MAX_BODY:
            self.close_connection = self.unread = True
            raise InvalidRequest("the request is too large")
        return self.rfile.read(size)

    def finish(self) -> None:
        """Read what a refused request still sends, up to 1 MB or 2 seconds, or the system may drop the answer."""
        if self.unread:
            try:
                self.connection.shutdown(socket.SHUT_WR)
                self.connection.settimeout(1)
                left, end = 1_000_000, time.monotonic() + 2
                while left > 0 and time.monotonic() < end and (data := self.rfile.read1(65_536)):
                    left -= len(data)
            except OSError:
                pass  # the other side has gone, so nobody is waiting for the answer
        super().finish()

    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def _handle(self, method: str) -> None:
        url = urlsplit(self.path)
        is_api = url.path.startswith("/api/")
        who = None
        try:
            if not self._local():
                self.close_connection = self.unread = True
                self._json(403, {"error": {"code": "not_local", "message": "this app answers only on localhost"}})
                return
            raw = self._body() if method == "POST" else b""
            query = {k: v[-1] for k, v in parse_qs(url.query).items()}
            if url.path == "/api/v1/health":
                self._json(200, {"status": "ok", "version": __version__,
                                 "release_events": self.app.db.count("release_events")})
            elif url.path.startswith("/api/v1/stage26/"):
                who = identify(self.headers.get("X-Meridian-User") or self._cookie_user())
                body = {}
                if method == "POST":
                    if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                        raise InvalidRequest("send JSON")
                    try:
                        body = json.loads(raw or b"{}")
                    except RecursionError as exc:
                        raise InvalidRequest("the JSON is nested too deeply") from exc
                    if not isinstance(body, dict):
                        raise InvalidRequest("send a JSON object")
                path = url.path.removeprefix("/api/v1/stage26")
                self._json(*stage26.api(self.app, method, path, query, body, who))
            elif is_api:
                raise NotFound("no such address")
            elif method == "POST" and url.path == "/session":
                sent = parse_qs(raw.decode("utf-8"))
                user = sent.get("user_id", [""])[0]
                who = identify(user)
                self._send(303, b"", "text/plain", {"Location": stage26.PREFIX,
                                                    "Set-Cookie": f"persona={user}; Path=/; HttpOnly; SameSite=Strict"})
            elif method == "GET" and url.path.removeprefix("/static/") in TYPES and url.path.startswith("/static/"):
                name = url.path.removeprefix("/static/")
                self._send(200, (STATIC / name).read_bytes(), TYPES[name])
            elif method == "GET":
                who = identify(self._cookie_user() or "u-cto-1")
                path = stage26.PREFIX if url.path == "/" else url.path
                if path != stage26.PREFIX and not path.startswith(f"{stage26.PREFIX}/"):
                    raise NotFound("There is no page at this address.")
                self._html(200, stage26.page(self.app, path, query, who), who)
            else:
                raise NotFound("no such address")
        except (BrokenPipeError, ConnectionError, TimeoutError):
            self.close_connection = True
        except Exception as exc:  # noqa: BLE001  every failure becomes a clear answer, and never a stack trace
            status, code, message = explain(exc)
            if is_api or method == "POST":
                self._json(status, {"error": {"code": code, "message": message}})
            else:
                self._html(status, stage26.site(self.app).error(status, message, who, url.path))


class Server(ThreadingHTTPServer):
    request_queue_size = 128
    daemon_threads = True


def make_server(db_path: Path | None = None, port: int = 0) -> Server:
    app = App(s26_pipeline.open_all(db_path)[0])
    return Server(("127.0.0.1", port), type("BoundHandler", (Handler,), {"app": app}))


def run(port: int) -> int:
    path = paths.db_path()
    server = make_server(path, port)
    if not server.RequestHandlerClass.app.db.count("release_events"):
        print("No data yet. Run `python -m meridian demo` first.")
        server.server_close()
        server.RequestHandlerClass.app.db.close()
        return 1
    print(f"The loyalty migration is running at http://localhost:{port}/modernization  (press Ctrl+C to stop)",
          flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Stopped.")
    finally:
        server.server_close()
        server.RequestHandlerClass.app.db.close()
    return 0
