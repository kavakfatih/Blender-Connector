"""Exercise the probe's HTTP boundary on a real loopback socket."""
from http.client import HTTPConnection
import importlib.util
from pathlib import Path
from threading import Thread
import unittest


source = Path(__file__).resolve().parents[1] / "10_WebMCP_Probe/server.py"
spec = importlib.util.spec_from_file_location("webmcp_probe_server", source)
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


class WebMCPProbeTests(unittest.TestCase):
    def setUp(self):
        self.server = probe.ProbeServer(0)
        self.addCleanup(self.server.server_close)
        worker = Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05})
        worker.start()
        self.addCleanup(worker.join)
        self.addCleanup(self.server.shutdown)

    def request(self, path="/", method="GET", **headers):
        connection = HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        try:
            connection.request(method, path, headers=headers)
            response = connection.getresponse()
            return response.status, response.headers, response.read()
        finally:
            connection.close()

    def test_serves_assets_on_ipv4_loopback(self):
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        for route in ("/", "/probe.js", "/probe.css"):
            with self.subTest(route=route):
                status, headers, body = self.request(route, Origin=self.server.origin)
                self.assertEqual(status, 200)
                self.assertTrue(body)
                self.assertEqual(headers["Cache-Control"], "no-store")
                self.assertIn("frame-ancestors 'none'", headers["Content-Security-Policy"])
                self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
                self.assertEqual(headers["Cross-Origin-Resource-Policy"], "same-origin")
                self.assertIsNone(headers.get("Access-Control-Allow-Origin"))
                self.assertIsNone(headers.get("Set-Cookie"))
        status, _, body = self.request(method="HEAD")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"")

    def test_rejects_foreign_hosts_and_origins(self):
        for headers in ({"Host": "another-origin.invalid"},
                        {"Origin": "https://another-origin.invalid"},
                        {"Origin": "null"},
                        {"Sec-Fetch-Site": "cross-site"},
                        {"Sec-Fetch-Site": "same-site"}):
            with self.subTest(headers=headers):
                status, _, _ = self.request(**headers)
                self.assertEqual(status, 403)

    def test_serves_only_fixed_files_and_has_no_http_tool_endpoint(self):
        for route in ("/mcp", "/server.py", "/../PROJECT_STATUS.md", "/probe.js?anything"):
            with self.subTest(route=route):
                status, _, _ = self.request(route)
                self.assertEqual(status, 404)
        for method in ("POST", "PUT", "OPTIONS"):
            with self.subTest(method=method):
                status, _, _ = self.request("/mcp", method=method)
                self.assertEqual(status, 501)
