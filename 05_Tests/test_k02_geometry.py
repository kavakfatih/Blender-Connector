"""Source-level mathematical tests only; not Blender runtime evidence."""
import importlib
import math
import types
import sys
import unittest
from pathlib import Path
pkg = types.ModuleType("k02_geometry_candidate")
pkg.__path__ = [str(Path(__file__).resolve().parents[1] / "04_Blender_Addon/blender_connector")]
sys.modules[pkg.__name__] = pkg
geometry = importlib.import_module(pkg.__name__ + ".k02_host")
GateError = importlib.import_module(pkg.__name__ + ".write_gate").GateError
cylinder_geometry, measure_vertices = geometry.cylinder_geometry, geometry.measure_vertices

P = {"name": "Cylinder", "diameter_mm": 100, "height_mm": 20}


class TestK02Geometry(unittest.TestCase):
    def test_dimensions(self):
        verts, faces = cylinder_geometry(P)
        self.assertEqual((len(verts), len(faces)), (128, 66))
        self.assertEqual(measure_vertices(verts, P), [100, 100, 20])
        for x, y, z in verts:
            self.assertAlmostEqual(math.hypot(x, y), 0.05)
            self.assertAlmostEqual(abs(z), 0.01)

    def test_closed_oriented_manifold(self):
        _, faces = cylinder_geometry(P)
        directed = set()
        for face in faces:
            for edge in zip(face, face[1:] + face[:1]):
                self.assertNotIn(edge, directed)
                directed.add(edge)
        self.assertEqual(len(directed), 384)
        self.assertTrue(all((b, a) in directed for a, b in directed))

    def test_bad_geometry(self):
        verts, _ = cylinder_geometry(P)
        for invalid in (verts[:-1], [(float("nan"), 0, 0)] + verts[1:],
                        [(0, 0, 0)] + verts[1:]):
            with self.assertRaisesRegex(GateError, "geometry_invalid"):
                measure_vertices(invalid, P)

    def test_input_bounds(self):
        for value in (0, True, 1001, float("inf")):
            with self.assertRaisesRegex(GateError, "invalid_input"):
                cylinder_geometry(dict(P, diameter_mm=value))
