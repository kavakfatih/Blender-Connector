import http.client
import importlib.util
import json
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parents[1] / "04_Blender_Addon/blender_connector"
def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

from bridge_test_support import pumped
Bridge = pumped(load("bridge").Bridge)
build_snapshot = load("snapshot").build_snapshot

class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.bridge = Bridge()
        self.bridge.start()
        self.addCleanup(self.bridge.stop)

    def request(self, path="/v1/health", token=None, method="GET", host=None):
        conn = http.client.HTTPConnection("127.0.0.1", int(self.bridge.endpoint.rsplit(":", 1)[1]), timeout=3)
        try:
            headers = {"Authorization": "Bearer " + (self.bridge.token if token is None else token)}
            if host:
                headers["Host"] = host
            conn.request(method, path, headers=headers)
            response = conn.getresponse()
            return response.status, json.loads(response.read())
        finally:
            conn.close()

    def test_health(self):
        status, data = self.request()
        self.assertEqual(status, 200)
        self.assertFalse(data["snapshot_ready"])

    def test_snapshot(self):
        self.bridge.publish({"scene": "synthetic"})
        status, data = self.request("/v1/scene")
        self.assertEqual(status, 200)
        self.assertEqual(data["scene"]["scene"], "synthetic")

    def test_unavailable(self):
        self.assertEqual(self.request("/v1/scene")[0], 503)

    def test_invalidate(self):
        self.bridge.publish({"scene": "synthetic"})
        self.bridge.invalidate()
        self.assertEqual(self.request("/v1/scene")[0], 503)

    def test_wrong_token(self):
        self.assertEqual(self.request(token="wrong")[0], 401)

    def test_host(self):
        self.assertEqual(self.request(host="example.invalid")[0], 400)

    def test_write(self):
        self.assertEqual(self.request(method="POST")[0], 405)

    def test_unknown_route(self):
        self.assertEqual(self.request("/execute")[0], 404)

    def test_restart(self):
        old = self.bridge.token
        self.bridge.stop()
        self.bridge.start()
        self.assertNotEqual(old, self.bridge.token)
        self.assertEqual(self.request(token=old)[0], 401)

class SnapshotTests(unittest.TestCase):
    def test_synthetic_scene(self):
        obj = NS(name="Ring", type="MESH", dimensions=(0.1,0.1,0.03),
                 parent=None, material_slots=[NS(material=NS(name="Steel"))])
        scene = NS(name="Test", frame_current=1, objects=[obj],
                   unit_settings=NS(system="METRIC", scale_length=1.0),
                   collection=NS(children=[]), camera=None)
        data = build_snapshot(NS(context=NS(scene=scene), app=NS(version_string="4.5.0")))
        self.assertEqual(data["objects"][0]["dimensions_bu"], [0.1,0.1,0.03])
        self.assertEqual(data["objects"][0]["materials"], ["Steel"])
        self.assertEqual(data["units"]["system"], "METRIC")
        self.assertEqual(data["object_count"], 1)
