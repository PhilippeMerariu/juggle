"""HTTP server: serves the JSON API under /api/ and the static frontend for everything else."""

import json
import logging
import mimetypes
import posixpath
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from . import __version__, api, auth, db
from .errors import AppError, MethodNotAllowed, NotFound, UnsupportedMediaType, ValidationError

STATIC_DIR = Path(__file__).parent / "static"
MAX_BODY_BYTES = 1024 * 1024

log = logging.getLogger("juggle")


class Request:
    """Everything an API handler needs, independent of http.server."""

    def __init__(self, method, path, query, params, body, conn, headers):
        self.method = method
        self.path = path
        self.query = query
        self.params = params
        self.body = body
        self.conn = conn
        self.headers = headers
        self.user_id = None


class JuggleServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, address, db_path):
        self.db_path = db_path
        super().__init__(address, JuggleHandler)


class JuggleHandler(BaseHTTPRequestHandler):
    server_version = "Juggle/" + __version__

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_PUT(self):
        self._dispatch("PUT")

    def do_DELETE(self):
        self._dispatch("DELETE")

    def log_message(self, fmt, *args):
        log.debug("%s - %s", self.address_string(), fmt % args)

    def _dispatch(self, method):
        parts = urlsplit(self.path)
        path = parts.path
        if path.startswith("/api/") or path == "/api":
            self._handle_api(method, path, parse_qs(parts.query))
        elif method == "GET":
            self._serve_static(path)
        else:
            self._send_json(405, MethodNotAllowed("Method not allowed.").to_dict())

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if length == 0:
            return {}
        if length > MAX_BODY_BYTES:
            raise ValidationError("Request body is too large.")
        content_type = (self.headers.get("Content-Type") or "").split(";")[0].strip()
        if content_type != "application/json":
            raise UnsupportedMediaType("Send JSON with Content-Type: application/json.")
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise ValidationError("Request body is not valid JSON.")

    def _handle_api(self, method, path, query):
        conn = None
        try:
            handler, params = api.match(method, path)
            if handler is None:
                if params:
                    raise MethodNotAllowed("Method not allowed.")
                raise NotFound("No such API endpoint.")
            body = self._read_json_body() if method in ("POST", "PUT") else {}
            conn = db.connect(self.server.db_path)
            request = Request(method, path, query, params, body, conn, self.headers)
            request.user_id = auth.current_user_id(request)
            status, payload = handler(request)
            conn.commit()
            self._send_json(status, payload)
        except AppError as exc:
            if conn is not None:
                conn.rollback()
            self._send_json(exc.status, exc.to_dict())
        except sqlite3.IntegrityError as exc:
            if conn is not None:
                conn.rollback()
            log.warning("Integrity error on %s %s: %s", method, path, exc)
            self._send_json(409, {"error": {"code": "conflict", "message": "Database constraint failed."}})
        except Exception:
            if conn is not None:
                conn.rollback()
            log.exception("Unhandled error on %s %s", method, path)
            self._send_json(500, {"error": {"code": "internal_error", "message": "Unexpected server error."}})
        finally:
            if conn is not None:
                conn.close()

    def _send_json(self, status, payload):
        body = b"" if payload is None else json.dumps(payload).encode("utf-8")
        self.send_response(status)
        if payload is not None:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if body:
            self.wfile.write(body)

    def _serve_static(self, url_path):
        relative = posixpath.normpath(unquote(url_path)).lstrip("/")
        if relative in ("", "."):
            relative = "index.html"
        root = STATIC_DIR.resolve()
        target = (root / relative).resolve()
        # Refuse anything that escapes the static directory (e.g. /../../etc/passwd).
        if root not in target.parents and target != root:
            self._send_plain(404, "Not found")
            return
        if not target.is_file():
            # Unknown paths fall back to the app shell; the frontend router handles them.
            target = root / "index.html"
        content_type = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        if target.suffix == ".js":
            content_type = "text/javascript"
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type + ("; charset=utf-8" if content_type.startswith("text/") else ""))
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(data)

    def _send_plain(self, status, text):
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def create_server(db_path, host="127.0.0.1", port=8765):
    """Run migrations and return a server ready for serve_forever()."""
    conn = db.connect(db_path)
    try:
        applied = db.migrate(conn)
        if applied:
            log.info("Applied migrations: %s", ", ".join(applied))
    finally:
        conn.close()
    return JuggleServer((host, port), db_path)
