"""Authenticated loopback-only diagnostic service (not an MCP server)."""
import hmac
import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

VERSION = "0.0.3"
HOST = "127.0.0.1"

class _Server(HTTPServer):
    def get_request(self):
        sock, addr = super().get_request()
        sock.settimeout(2.0)
        return sock, addr

class ConnectorService:
    """Single owner, explicit lifecycle. Ephemeral credentials never logged."""

    def __init__(self, port=0):
        if type(port) is not int or not 0 <= port <= 65535:
            raise ValueError("invalid port")
        self._port = port
        self._server = None
        self._thread = None
        self._token = None

    @property
    def endpoint(self):
        if self._server is None:
            raise RuntimeError("service not running")
        return f"http://{HOST}:{self._server.server_port}"

    @property
    def token(self):
        if self._token is None:
            raise RuntimeError("service not running")
        return self._token

    def start(self):
        if self._server is not None:
            raise RuntimeError("already running")
        token = secrets.token_urlsafe(32)

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def reply(self, code, payload):
                body = json.dumps(payload).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)
                self.close_connection = True

            def authorized(self):
                expected_host = f"{HOST}:{self.server.server_port}"
                if self.headers.get_all("Host") != [expected_host]:
                    self.reply(400, {"error": "invalid_host"})
                    return False
                values = self.headers.get_all("Authorization") or []
                expected = ("Bearer " + token).encode("ascii")
                if len(values) != 1 or not hmac.compare_digest(values[0].encode("utf-8"), expected):
                    self.reply(401, {"error": "unauthorized"})
                    return False
                return True

            def do_GET(self):
                if not self.authorized():
                    return
                if self.path != "/v1/health":
                    self.reply(404, {"error": "unknown_endpoint"})
                    return
                self.reply(200, {"status": "ok", "version": VERSION,
                                 "blender_connected": False,
                                 "chatgpt_connected": False})

            def do_POST(self):
                if self.authorized():
                    self.reply(405, {"error": "method_not_allowed"})

        server = _Server((HOST, self._port), Handler)
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True)
        try:
            thread.start()
        except BaseException:
            server.server_close()
            raise
        self._server, self._thread, self._token = server, thread, token
        return self

    def stop(self):
        if self._server is None:
            return
        self._server.shutdown()
        self._server.server_close()
        self._thread.join()
        self._server = self._thread = self._token = None

    def __enter__(self):
        return self.start()

    def __exit__(self, *_):
        self.stop()
