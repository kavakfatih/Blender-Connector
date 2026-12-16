"""Single-threaded, nonblocking loopback snapshot bridge; poll on Blender main thread."""
import hmac
import json
import secrets
import socket
import time

VERSION = "0.0.7"
MAX_BYTES = 2_000_000
MAX_HEADER = 8192
MAX_CLIENTS = 8
CHUNK = 65536

class Bridge:
    def __init__(self):
        self._server = self._token = self._snapshot = None
        self._clients = {}

    @property
    def running(self):
        return self._server is not None

    @property
    def endpoint(self):
        return f"http://127.0.0.1:{self._server.getsockname()[1]}" if self.running else None

    @property
    def token(self):
        return self._token

    def publish(self, data):
        body = json.dumps(data, allow_nan=False, ensure_ascii=True).encode("utf-8")
        if len(body) > MAX_BYTES:
            raise ValueError("snapshot too large")
        self._snapshot = (time.monotonic(), body)

    def invalidate(self):
        self._snapshot = None

    def start(self):
        if self.running:
            raise RuntimeError("already running")
        server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            server.bind(("127.0.0.1", 0))
            server.listen(MAX_CLIENTS)
            server.setblocking(False)
        except BaseException:
            server.close()
            raise
        self.invalidate()
        self._server, self._token = server, secrets.token_urlsafe(32)

    def _drop(self, conn):
        self._clients.pop(conn, None)
        conn.close()

    def stop(self):
        for conn in list(self._clients):
            self._drop(conn)
        if self.running:
            self._server.close()
        self._server = self._token = None
        self.invalidate()

    def _response(self, code, data=None, body=None):
        reasons = {200:"OK", 400:"Bad Request", 401:"Unauthorized",
                   404:"Not Found", 405:"Method Not Allowed", 503:"Service Unavailable"}
        if body is None:
            body = json.dumps(data).encode("ascii")
        header = (f"HTTP/1.1 {code} {reasons[code]}\r\nContent-Type: application/json\r\n"
                  f"Content-Length: {len(body)}\r\nCache-Control: no-store\r\n"
                  "Connection: close\r\n\r\n").encode("ascii")
        return memoryview(header + body)

    def _handle(self, raw):
        try:
            lines = raw.decode("ascii").split("\r\n")
            method, path, protocol = lines[0].split(" ")
            if protocol not in ("HTTP/1.0", "HTTP/1.1"):
                raise ValueError
            headers = {}
            for line in lines[1:]:
                key, value = line.split(":", 1)
                if not key or key.strip() != key:
                    raise ValueError
                headers.setdefault(key.lower(), []).append(value.strip())
        except (UnicodeError, ValueError):
            return self._response(400, {"error":"invalid_request"})
        if headers.get("host") != [self.endpoint.removeprefix("http://")]:
            return self._response(400, {"error":"invalid_host"})
        auth = headers.get("authorization", [])
        if len(auth) != 1 or not hmac.compare_digest(auth[0], "Bearer " + self._token):
            return self._response(401, {"error":"unauthorized"})
        if method != "GET":
            return self._response(405, {"error":"read_only"})
        if "transfer-encoding" in headers or headers.get("content-length", ["0"]) != ["0"]:
            return self._response(400, {"error":"request_body_not_allowed"})
        if path not in ("/v1/health", "/v1/scene"):
            return self._response(404, {"error":"unknown_endpoint"})
        snapshot = self._snapshot
        age = time.monotonic() - snapshot[0] if snapshot else None
        ready = age is not None and age <= 5.0
        if path == "/v1/health":
            return self._response(200, {"status":"ok", "bridge_version":VERSION,
                                         "snapshot_ready":ready})
        if not ready:
            return self._response(503, {"error":"snapshot_unavailable_or_stale"})
        body = ('{"snapshot_age_seconds":%.3f,"scene":' % age).encode("ascii") + snapshot[1] + b"}"
        return self._response(200, body=body)

    def poll(self):
        """Bounded work per tick. No socket operation blocks the Blender UI."""
        if not self.running:
            return
        now = time.monotonic()
        for conn, state in list(self._clients.items()):
            if now >= state["deadline"]:
                self._drop(conn)
        for _ in range(MAX_CLIENTS - len(self._clients)):
            try:
                conn, _ = self._server.accept()
            except BlockingIOError:
                break
            except OSError:
                self.stop()
                return
            conn.setblocking(False)
            self._clients[conn] = {"deadline":now + 2.0, "input":bytearray(), "output":None}
        for conn, state in list(self._clients.items()):
            try:
                if state["output"] is None:
                    part = conn.recv(MAX_HEADER)
                    if not part:
                        self._drop(conn)
                        continue
                    state["input"].extend(part)
                    idx = state["input"].find(b"\r\n\r\n")
                    if idx < 0 and len(state["input"]) <= MAX_HEADER:
                        continue
                    if idx < 0 or idx > MAX_HEADER:
                        state["output"] = self._response(400, {"error":"header_too_large"})
                    else:
                        state["output"] = self._handle(bytes(state["input"][:idx]))
                    state["input"].clear()
                sent = conn.send(state["output"][:CHUNK])
                if sent == 0:
                    self._drop(conn)
                    continue
                state["output"] = state["output"][sent:]
                if not state["output"]:
                    self._drop(conn)
            except BlockingIOError:
                continue
            except OSError:
                self._drop(conn)
