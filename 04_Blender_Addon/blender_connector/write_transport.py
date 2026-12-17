"""Experimental K01b loopback receiver, not registered or launched by add-on.

One request per connection. The v2 candidate client MUST half-close its
sending side after the complete HTTP frame; only then can dispatch occur.
This deliberately rejects trailing bytes even if sent in a later TCP packet.
No bpy or host call runs off the creating (main) thread.
"""
import json
import secrets
import socket
import threading
import time
from .write_http import dispatch, MAX_HEADER, MAX_BODY
from .write_gate import GateError

MAX_CLIENTS = 8
DEADLINE = 2.0
SESSION_TTL = 15 * 60.0  # Absolute local session lifetime; never extended remotely.
MAX_FRAME = MAX_HEADER + 4 + MAX_BODY
REASONS = {200: "OK", 400: "Bad Request", 401: "Unauthorized",
           404: "Not Found", 405: "Method Not Allowed", 409: "Conflict",
           413: "Content Too Large", 503: "Service Unavailable"}


def response(status, data, protocol="bc-write-v2"):
    body = json.dumps(data, ensure_ascii=True, allow_nan=False).encode("ascii")
    head = (f"HTTP/1.1 {status} {REASONS[status]}\r\n"
            f"Content-Length: {len(body)}\r\nContent-Type: application/json\r\n"
            f"X-BC-Protocol: {protocol}\r\nCache-Control: no-store\r\nConnection: close\r\n\r\n").encode("ascii")
    return memoryview(head + body)


class CandidateTransport:
    def __init__(self, host, clock=time.monotonic):
        if threading.current_thread() is not threading.main_thread():
            raise RuntimeError("wrong_thread")
        self.host = host
        self.clock = clock
        self.lease_deadline = None
        self.server = self.token = None
        self.clients = {}

    def _thread(self):
        if threading.current_thread() is not threading.main_thread():
            raise RuntimeError("wrong_thread")

    @property
    def endpoint(self):
        return ("127.0.0.1:" + str(self.server.getsockname()[1])) if self.server else None

    def start(self):
        self._thread()
        if self.server:
            raise RuntimeError("already_running")
        self.host.validate_local()
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.bind(("127.0.0.1", 0))
            sock.listen(MAX_CLIENTS)
            sock.setblocking(False)
        except BaseException:
            sock.close()
            raise
        self.server, self.token = sock, secrets.token_urlsafe(32)
        self.lease_deadline = self.clock() + SESSION_TTL

    def _drop(self, conn):
        self.clients.pop(conn, None)
        conn.close()

    def stop(self):
        self._thread()
        for conn in list(self.clients):
            self._drop(conn)
        if self.server:
            self.server.close()
        self.server = self.token = None
        self.lease_deadline = None
        self.host.revoke_local()

    def require_active(self):
        """Local UI and receiver share the same fail-closed validity check."""
        self._thread()
        if not self.server:
            raise GateError("write_disabled")
        if self.lease_deadline is None or self.clock() >= self.lease_deadline:
            self.stop()
            raise GateError("write_disabled")
        try:
            self.host.validate_local()
        except Exception:
            self.stop()
            raise GateError("write_disabled") from None

    def _dispatch(self, raw):
        return dispatch(raw, self.endpoint, self.token, self.host)

    def _response(self, status, data):
        return response(status, data)

    def poll(self):
        self._thread()
        try:
            self.require_active()
        except GateError:
            return
        now = self.clock()
        for conn, state in list(self.clients.items()):
            if now >= state["deadline"]:
                self._drop(conn)
        for _ in range(MAX_CLIENTS - len(self.clients)):
            try:
                conn, _ = self.server.accept()
            except BlockingIOError:
                break
            except OSError:
                self.stop()
                return
            conn.setblocking(False)
            self.clients[conn] = {"deadline": now + DEADLINE, "input": bytearray(), "output": None}
        for conn, state in list(self.clients.items()):
            try:
                if state["output"] is None:
                    part = conn.recv(min(4096, MAX_FRAME + 1 - len(state["input"])))
                    if part:
                        state["input"].extend(part)
                        if len(state["input"]) > MAX_FRAME:
                            self._drop(conn)
                        continue
                    # EOF proves there can be no further request bytes.
                    status, data = self._dispatch(bytes(state["input"]))
                    # Even successful requests cannot extend this local session.
                    state["input"].clear()
                    state["output"] = self._response(status, data)
                sent = conn.send(state["output"][:4096])
                if not sent:
                    self._drop(conn)
                    continue
                state["output"] = state["output"][sent:]
                if not state["output"]:
                    self._drop(conn)
            except BlockingIOError:
                continue
            except OSError:
                self._drop(conn)
