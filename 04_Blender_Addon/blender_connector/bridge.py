"""Loopback-only read-only HTTP snapshot bridge. No bpy calls in worker."""
import hmac
import json
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

VERSION = "0.0.5"
MAX_BYTES = 2_000_000

class _Server(HTTPServer):
    def get_request(self):
        sock, addr = super().get_request()
        sock.settimeout(2.0)
        return sock, addr

class Bridge:
    def __init__(self):
        self._server = self._thread = self._token = None
        self._lock = threading.Lock()
        self._snapshot = None

    @property
    def running(self):
        return self._server is not None

    @property
    def endpoint(self):
        return f"http://127.0.0.1:{self._server.server_port}" if self.running else None

    @property
    def token(self):
        return self._token

    def publish(self, data):
        body = json.dumps(data, allow_nan=False, ensure_ascii=True).encode("utf-8")
        if len(body) > MAX_BYTES:
            raise ValueError("snapshot too large")
        with self._lock:
            self._snapshot = (time.monotonic(), body)

    def invalidate(self):
        with self._lock:
            self._snapshot = None

    def start(self):
        if self.running:
            raise RuntimeError("already running")
        self.invalidate()
        token = secrets.token_urlsafe(32)
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def reply(self, status, data):
                body = json.dumps(data).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)
                self.close_connection = True

            def authorized(self):
                if self.headers.get_all("Host") != [f"127.0.0.1:{self.server.server_port}"]:
                    self.reply(400, {"error": "invalid_host"})
                    return False
                values = self.headers.get_all("Authorization") or []
                if len(values) != 1 or not hmac.compare_digest(
                    values[0].encode("utf-8"), ("Bearer " + token).encode("ascii")
                ):
                    self.reply(401, {"error": "unauthorized"})
                    return False
                return True

            def do_GET(self):
                if not self.authorized():
                    return
                if self.path not in ("/v1/health", "/v1/scene"):
                    self.reply(404, {"error": "unknown_endpoint"})
                    return
                with owner._lock:
                    snapshot = owner._snapshot
                age = time.monotonic() - snapshot[0] if snapshot else None
                ready = age is not None and age <= 5.0
                if self.path == "/v1/health":
                    self.reply(200, {"status": "ok", "bridge_version": VERSION,
                                     "snapshot_ready": ready})
                elif not ready:
                    self.reply(503, {"error": "snapshot_unavailable_or_stale"})
                else:
                    self.reply(200, {"snapshot_age_seconds": round(age, 3),
                                     "scene": json.loads(snapshot[1])})

            def do_POST(self):
                if self.authorized():
                    self.reply(405, {"error": "read_only"})

        server = _Server(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever,
                                  kwargs={"poll_interval": 0.1}, daemon=True)
        try:
            thread.start()
        except BaseException:
            server.server_close()
            raise
        self._server, self._thread, self._token = server, thread, token

    def stop(self):
        if self.running:
            self._server.shutdown()
            self._server.server_close()
            self._thread.join()
            self._server = self._thread = self._token = None
        self.invalidate()
