"""Real loopback TCP, fake trusted host, no Blender or MCP runtime."""
import importlib
from pathlib import Path
import socket
import sys
import time
import types
import unittest

pkg = types.ModuleType("k01_transport_candidate")
pkg.__path__ = [str(Path(__file__).resolve().parents[1] / "04_Blender_Addon/blender_connector")]
sys.modules[pkg.__name__] = pkg
transport = importlib.import_module(pkg.__name__ + ".write_transport")
gate = importlib.import_module(pkg.__name__ + ".write_gate")


class Host:
    def __init__(self):
        self.binding = True
        self.calls = 0
        self.revoked = False
    def validate_local(self):
        if self.binding is None:
            gate.fail("wrong_scene")
    def status(self):
        self.calls += 1
        return {"revision": 0}
    def revoke_local(self):
        self.binding = None
        self.revoked = True


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.host = Host()
        self.server = transport.CandidateTransport(self.host)
        self.server.start()
        self.addCleanup(self.server.stop)

    def client(self):
        sock = socket.create_connection(("127.0.0.1", int(self.server.endpoint.split(":")[1])), timeout=1)
        self.addCleanup(sock.close)
        return sock

    def frame(self, token=None):
        return (f"POST /v2/write/status HTTP/1.1\r\nHost: {self.server.endpoint}\r\n"
                f"Authorization: Bearer {token or self.server.token}\r\n"
                "Content-Type: application/json\r\nContent-Length: 2\r\n\r\n{}").encode()

    def pump(self):
        for _ in range(8):
            self.server.poll()

    def finish(self, sock):
        sock.shutdown(socket.SHUT_WR)
        # Poll until the actual FIN/reply reaches the receiver. Fixed back-to-back
        # polls can outrun kernel TCP delivery on loaded runners (macOS observed).
        # The production receiver and its deadlines are unchanged.
        sock.setblocking(False)
        result = bytearray()
        deadline = time.monotonic() + 1.5
        while time.monotonic() < deadline:
            self.server.poll()
            try:
                chunk = sock.recv(4096)
            except BlockingIOError:
                time.sleep(0.002)
                continue
            if not chunk:
                return bytes(result)
            result.extend(chunk)
        self.fail("bounded loopback response timeout")

    def test_half_close_required_and_fragmented_frame(self):
        sock = self.client()
        raw = self.frame()
        sock.sendall(raw[:20])
        self.pump()
        sock.sendall(raw[20:])
        self.pump()
        self.assertEqual(self.host.calls, 0)
        self.assertIn(b"200 OK", self.finish(sock))
        self.assertEqual(self.host.calls, 1)

    def test_delayed_trailing_data_never_dispatched(self):
        sock = self.client()
        sock.sendall(self.frame())
        self.pump()
        self.assertEqual(self.host.calls, 0)
        sock.sendall(b"EXTRA")
        self.assertIn(b"400 Bad Request", self.finish(sock))
        self.assertEqual(self.host.calls, 0)

    def test_wrong_token(self):
        sock = self.client()
        sock.sendall(self.frame("wrong"))
        self.assertIn(b"401 Unauthorized", self.finish(sock))
        self.assertEqual(self.host.calls, 0)

    def test_stop_closes_pending_and_revokes(self):
        sock = self.client()
        sock.sendall(self.frame())
        self.pump()
        self.server.stop()
        self.assertTrue(self.host.revoked)
        self.assertIsNone(self.server.endpoint)
        self.assertEqual(self.host.calls, 0)

    def test_session_expiry_revokes_without_request(self):
        sock = self.client()
        sock.sendall(self.frame())
        self.pump()
        self.server.lease_deadline = self.server.clock() - 1
        self.server.poll()
        self.assertTrue(self.host.revoked)
        self.assertIsNone(self.server.endpoint)
        self.assertEqual(self.host.calls, 0)

    def test_no_remote_request_extends_session(self):
        old = self.server.clock() + 10
        self.server.lease_deadline = old
        sock = self.client()
        sock.sendall(self.frame("wrong"))
        self.assertIn(b"401 Unauthorized", self.finish(sock))
        self.assertEqual(self.server.lease_deadline, old)
        sock = self.client()
        sock.sendall(self.frame())
        self.assertIn(b"200 OK", self.finish(sock))
        self.assertEqual(self.server.lease_deadline, old)

    def test_fixed_fifteen_minute_boundary(self):
        now = [100.0]
        host = Host()
        server = transport.CandidateTransport(host, clock=lambda: now[0])
        server.start()
        self.addCleanup(server.stop)
        self.assertEqual(server.lease_deadline, 1000.0)
        now[0] = 999.999
        server.require_active()
        self.assertFalse(host.revoked)
        now[0] = 1000.0
        server.poll()
        self.assertTrue(host.revoked)
        self.assertIsNone(server.token)
        self.assertIsNone(server.server)

    def test_revoked_host_closes_listener_and_pending_socket(self):
        sock = self.client()
        sock.sendall(self.frame())
        self.pump()
        self.host.revoke_local()
        self.server.poll()
        self.assertIsNone(self.server.endpoint)
        self.assertIsNone(self.server.token)
        self.assertFalse(self.server.clients)
        self.assertEqual(self.host.calls, 0)

    def test_start_requires_valid_local_host(self):
        self.server.stop()
        with self.assertRaises(gate.GateError):
            self.server.start()
        self.assertIsNone(self.server.endpoint)

    def test_expired_lease_blocks_local_action_before_poll(self):
        self.server.lease_deadline = self.server.clock() - 1
        with self.assertRaises(gate.GateError):
            self.server.require_active()
        self.assertTrue(self.host.revoked)
        self.assertIsNone(self.server.endpoint)

    def test_deadline_drops_unfinished_frame(self):
        sock = self.client()
        sock.sendall(self.frame()[:10])
        self.pump()
        self.assertEqual(len(self.server.clients), 1)
        for state in self.server.clients.values():
            state["deadline"] = time.monotonic() - 1
        self.server.poll()
        self.assertEqual(len(self.server.clients), 0)
        self.assertEqual(self.host.calls, 0)
