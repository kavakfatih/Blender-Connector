import http.client
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "09_Connector_Desktop"))
from core import ConnectorService

class CoreTests(unittest.TestCase):
    def setUp(self):
        self.service = ConnectorService().start()
        self.addCleanup(self.service.stop)

    def request(self, path="/v1/health", auth=True, host=None, method="GET"):
        conn = http.client.HTTPConnection("127.0.0.1", int(self.service.endpoint.rsplit(":", 1)[1]), timeout=3)
        self.addCleanup(conn.close)
        headers = {}
        if auth:
            headers["Authorization"] = "Bearer " + self.service.token
        if host:
            headers["Host"] = host
        conn.request(method, path, headers=headers)
        r = conn.getresponse()
        return r.status, json.loads(r.read())

    def test_health(self):
        status, data = self.request()
        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")
        self.assertFalse(data["blender_connected"])
        self.assertFalse(data["chatgpt_connected"])

    def test_missing_auth(self):
        self.assertEqual(self.request(auth=False)[0], 401)

    def test_invalid_host(self):
        self.assertEqual(self.request(host="example.invalid")[0], 400)

    def test_unknown_route(self):
        self.assertEqual(self.request(path="/execute")[0], 404)

    def test_write_disabled(self):
        self.assertEqual(self.request(method="POST")[0], 405)

    def test_restart_rotates_token(self):
        old = self.service.token
        self.service.stop()
        self.service.start()
        self.assertNotEqual(old, self.service.token)
        self.assertEqual(self.request()[0], 200)

    def test_double_start(self):
        with self.assertRaises(RuntimeError):
            self.service.start()

    def test_stopped(self):
        self.service.stop()
        with self.assertRaises(RuntimeError):
            _ = self.service.endpoint
