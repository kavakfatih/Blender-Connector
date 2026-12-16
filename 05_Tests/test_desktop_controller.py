import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "09_Connector_Desktop"))
from desktop.controller import DesktopController

class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.controller = DesktopController()
        self.addCleanup(self.controller.stop)

    def test_initially_stopped(self):
        self.assertEqual(self.controller.status()["service"], "stopped")

    def test_real_health(self):
        self.controller.start()
        result = self.controller.status()
        self.assertEqual(result["service"], "running")
        self.assertEqual(result["core_version"], "0.0.3")
        self.assertFalse(result["blender_connected"])
        self.assertFalse(result["chatgpt_connected"])

    def test_restart(self):
        self.controller.start()
        self.controller.stop()
        self.controller.start()
        self.assertEqual(self.controller.status()["service"], "running")

    def test_stop(self):
        self.controller.start()
        self.controller.stop()
        self.assertFalse(self.controller.running)
        self.assertEqual(self.controller.status()["service"], "stopped")

    def test_double_start(self):
        self.controller.start()
        with self.assertRaises(RuntimeError):
            self.controller.start()

    def test_unreachable(self):
        self.controller.start()
        self.controller._service.stop()
        self.assertEqual(self.controller.status()["service"], "unreachable")
