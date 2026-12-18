"""Offline HTTP framing/dispatch tests (no socket, no bpy)."""
import importlib
import json
from pathlib import Path
import sys
import types
import unittest

pkg = types.ModuleType("k01_candidate")
pkg.__path__ = [str(Path(__file__).resolve().parents[1] / "04_Blender_Addon/blender_connector")]
sys.modules[pkg.__name__] = pkg
http = importlib.import_module("k01_candidate.write_http")
gate = importlib.import_module("k01_candidate.write_gate")


class Host:
    def __init__(self):
        self.calls = []
    def status(self):
        self.calls.append("status")
        return {"revision": 0}
    def plan(self, data):
        self.calls.append("plan")
        return data
    def operation_status(self, operation_id):
        self.calls.append("operation")
        return {"operation_id": operation_id}
    def apply(self, operation_id):
        self.calls.append("apply")
        gate.fail("apply_not_available")


class HttpTests(unittest.TestCase):
    def setUp(self):
        self.host = Host()

    def send(self, body=b"{}", path="/v2/write/status", method="POST",
             hostname="127.0.0.1:1234", auth="Bearer test-token", extra=(),
             length=None, content_type="application/json"):
        if length is None:
            length = str(len(body))
        head = [f"{method} {path} HTTP/1.1", f"Host: {hostname}",
                f"Authorization: {auth}", f"Content-Type: {content_type}",
                f"Content-Length: {length}", *extra]
        return http.dispatch(("\r\n".join(head) + "\r\n\r\n").encode("ascii") + body,
                             "127.0.0.1:1234", "test-token", self.host)

    def test_authenticated_status(self):
        self.assertEqual(self.send(), (200, {"revision": 0}))
        self.assertEqual(self.host.calls, ["status"])

    def test_bad_host_and_token(self):
        self.assertEqual(self.send(hostname="localhost")[0], 400)
        self.assertEqual(self.send(auth="Bearer wrong")[0], 401)
        self.assertFalse(self.host.calls)

    def test_disallow_remote_approval_and_unknown_methods(self):
        for path in ("/v2/write/approve", "/v2/write/arm", "/v2/write/revoke", "/execute"):
            self.assertEqual(self.send(path=path)[0], 404)
        self.assertEqual(self.send(method="GET")[0], 405)
        self.assertFalse(self.host.calls)

    def test_duplicate_headers_and_framing(self):
        for extra in (("Content-Length: 2",), ("Host: bad",),
                      ("Authorization: Bearer x",), ("Transfer-Encoding: chunked",),
                      ("Expect: 100-continue",), (" X: folded",)):
            self.assertEqual(self.send(extra=extra)[0], 400)
        for length in ("0", "1", "3", "-1", "+2", "02", "2, 2"):
            self.assertEqual(self.send(length=length)[0], 400)
        self.assertFalse(self.host.calls)

    def test_oversize_and_content_type(self):
        self.assertEqual(self.send(body=b"x"*8193)[0], 413)
        self.assertEqual(self.send(length="8193")[0], 413)
        self.assertEqual(self.send(content_type="text/plain")[0], 400)
        self.assertFalse(self.host.calls)

    def test_json_rejections(self):
        for body in (b"{", b"[]", b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":Infinity}', b'{"x":1e999}', b'{"x":-1e999}',
                     b'{"x":"\xff"}', b"{}{}"):
            self.assertEqual(self.send(body=body)[0], 400)
        self.assertFalse(self.host.calls)

    def test_allowlisted_apply_remains_disabled(self):
        self.assertEqual(self.send(path="/v2/write/apply", body=b'{"operation_id":"x"}'),
                         (409, {"error": "apply_not_available"}))
        self.assertEqual(self.send(path="/v2/write/apply", body=b'{"operation_id":"x","extra":1}')[0], 400)
        self.assertEqual(self.host.calls, ["apply"])
