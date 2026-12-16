import importlib.util
import json
import sys
import unittest
from pathlib import Path
from bridge_test_support import pumped

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "09_Connector_Desktop"))
from desktop.blender_client import BlenderSession, BlenderClient, PairingError, BridgeError

spec = importlib.util.spec_from_file_location("test_bridge_impl", ROOT / "04_Blender_Addon/blender_connector/bridge.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

class IntegrationTests(unittest.TestCase):
    def setUp(self):
        self.bridge = pumped(mod.Bridge)()
        self.bridge.start()
        self.addCleanup(self.bridge.stop)
        self.session = BlenderSession()
        self.raw = json.dumps({"endpoint": self.bridge.endpoint, "token": self.bridge.token})

    def publish(self, **overrides):
        scene = {"scene": "Synthetic", "object_count": 1, "objects_truncated": False,
                 "units": {"system": "METRIC", "scale_length": 1.0},
                 "objects": [{"name": "Ring", "type": "MESH", "dimensions_bu": [0.1, 0.1, 0.03]}]}
        scene.update(overrides)
        self.bridge.publish(scene)

    def test_pair_and_read(self):
        self.publish()
        self.session.pair(self.raw)
        self.assertEqual(self.session.status(), "Connected")
        self.assertEqual(self.session.read_scene()["objects"][0]["name"], "Ring")

    def test_pending_snapshot(self):
        self.session.pair(self.raw)
        self.assertEqual(self.session.status(), "Waiting for snapshot")
        with self.assertRaises(BridgeError):
            self.session.read_scene()

    def test_wrong_token(self):
        with self.assertRaises(BridgeError):
            self.session.pair(json.dumps({"endpoint": self.bridge.endpoint, "token": "x"*43}))
        self.assertFalse(self.session.paired)

    def test_nonlocal_endpoints(self):
        for endpoint in ("http://example.com:80", "http://127.0.0.1:80/x",
                         "http://127.0.0.1:80@evil.invalid", "http://127.0.0.1:65536",
                         "https://127.0.0.1:80", "http://localhost:80"):
            with self.subTest(endpoint=endpoint), self.assertRaises(PairingError):
                BlenderClient(json.dumps({"endpoint": endpoint, "token": "x"*43}))

    def test_bad_token(self):
        with self.assertRaises(PairingError):
            BlenderClient(json.dumps({"endpoint": self.bridge.endpoint, "token": "short"}))

    def test_disconnect(self):
        self.session.pair(self.raw)
        self.session.disconnect()
        self.assertEqual(self.session.status(), "Not paired")
        with self.assertRaises(BridgeError):
            self.session.read_scene()

    def test_bridge_stops(self):
        self.session.pair(self.raw)
        self.bridge.stop()
        self.assertEqual(self.session.status(), "Unavailable")

    def test_invalid_snapshot(self):
        self.publish(objects=[{"name": "Bad", "type": "MESH", "dimensions_bu": [1, 2]}])
        self.session.pair(self.raw)
        with self.assertRaises(BridgeError):
            self.session.read_scene()

    def test_invalidated_snapshot(self):
        self.publish()
        self.session.pair(self.raw)
        self.bridge.invalidate()
        with self.assertRaises(BridgeError):
            self.session.read_scene()

    def test_failed_pair_preserves_previous(self):
        self.publish()
        self.session.pair(self.raw)
        with self.assertRaises(PairingError):
            self.session.pair("bad")
        self.assertEqual(self.session.status(), "Connected")
