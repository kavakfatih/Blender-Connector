"""K06b deterministic primitive topology tests; no bpy or transport."""
from dataclasses import replace
import importlib
import math
from pathlib import Path
import sys
import types
import unittest

ROOT = Path(__file__).resolve().parents[1] / "04_Blender_Addon" / "blender_connector"
pkg = types.ModuleType("k06b_geometry_candidate")
pkg.__path__ = [str(ROOT)]
sys.modules[pkg.__name__] = pkg
geometry = importlib.import_module(pkg.__name__ + ".primitive_geometry")
gate = importlib.import_module(pkg.__name__ + ".write_gate")
legacy = importlib.import_module(pkg.__name__ + ".k02_host")

VALID = {
    "create_box": {"name": "Box_01", "width_mm": 20, "depth_mm": 30, "height_mm": 40},
    "create_cylinder": {"name": "Cylinder_01", "diameter_mm": 100, "height_mm": 20},
    "create_cone": {"name": "Cone_01", "base_diameter_mm": 100,
                    "top_diameter_mm": 0, "height_mm": 50},
    "create_uv_sphere": {"name": "Sphere_01", "diameter_mm": 50},
}


class PrimitiveGeometryTests(unittest.TestCase):
    def test_expected_topology_and_dimensions(self):
        expected = {
            "create_box": (8, 12, 6, (20.0, 30.0, 40.0)),
            "create_cylinder": (128, 192, 66, (100.0, 100.0, 20.0)),
            "create_cone": (65, 128, 65, (100.0, 100.0, 50.0)),
            "create_uv_sphere": (482, 992, 512, (50.0, 50.0, 50.0)),
        }
        for operation, args in VALID.items():
            with self.subTest(operation=operation):
                mesh = geometry.generate_mesh(operation, args)
                metrics = geometry.measure_mesh(mesh)
                vertices, edges, faces, dimensions = expected[operation]
                self.assertEqual(
                    (metrics.vertex_count, metrics.edge_count, metrics.face_count),
                    (vertices, edges, faces))
                self.assertEqual(metrics.dimensions_mm, dimensions)
                self.assertEqual(metrics.euler_characteristic, 2)
                self.assertGreater(metrics.signed_volume_mm3, 0.0)

    def test_frustum_topology_and_largest_diameter(self):
        mesh = geometry.generate_mesh("create_cone", {
            "name": "Frustum", "base_diameter_mm": 60,
            "top_diameter_mm": 100, "height_mm": 80})
        metrics = geometry.measure_mesh(mesh)
        self.assertEqual((metrics.vertex_count, metrics.edge_count, metrics.face_count),
                         (128, 192, 66))
        self.assertEqual(metrics.dimensions_mm, (100.0, 100.0, 80.0))

    def test_cylinder_is_identical_to_accepted_k02_geometry(self):
        args = VALID["create_cylinder"]
        new_mesh = geometry.generate_mesh("create_cylinder", args)
        old_vertices, old_faces = legacy.cylinder_geometry(args)
        self.assertEqual(new_mesh.vertices, tuple(tuple(v) for v in old_vertices))
        self.assertEqual(new_mesh.faces, tuple(tuple(f) for f in old_faces))

    def test_all_faces_are_outward_wound(self):
        for operation, args in VALID.items():
            with self.subTest(operation=operation):
                mesh = geometry.generate_mesh(operation, args)
                for face in mesh.faces:
                    a = mesh.vertices[face[0]]
                    b = mesh.vertices[face[1]]
                    c = mesh.vertices[face[2]]
                    ab = tuple(b[i] - a[i] for i in range(3))
                    ac = tuple(c[i] - a[i] for i in range(3))
                    normal = geometry._cross(ab, ac)
                    center = tuple(
                        sum(mesh.vertices[index][axis] for index in face) / len(face)
                        for axis in range(3))
                    self.assertGreater(geometry._dot(normal, center), 0.0)

    def test_geometry_is_deterministic_and_immutable(self):
        for operation, args in VALID.items():
            first = geometry.generate_mesh(operation, args)
            second = geometry.generate_mesh(operation, args)
            self.assertEqual(first, second)
            self.assertIs(type(first.vertices), tuple)
            self.assertIs(type(first.faces), tuple)
            with self.assertRaises(Exception):
                first.vertices[0][0] = 10.0

    def test_smallest_and_largest_dimensions(self):
        small = geometry.generate_mesh("create_box", {
            "name": "Min", "width_mm": 1, "depth_mm": 1, "height_mm": 1})
        large = geometry.generate_mesh("create_box", {
            "name": "Max", "width_mm": 1000, "depth_mm": 1000, "height_mm": 1000})
        self.assertEqual(geometry.measure_mesh(small).dimensions_mm, (1.0, 1.0, 1.0))
        self.assertEqual(geometry.measure_mesh(large).dimensions_mm,
                         (1000.0, 1000.0, 1000.0))

    def test_invalid_payloads_fail_closed(self):
        invalid = [
            ("create_box", dict(VALID["create_box"], width_mm=True)),
            ("create_box", dict(VALID["create_box"], width_mm=float("nan"))),
            ("create_cone", dict(VALID["create_cone"], top_diameter_mm=1001)),
            ("create_uv_sphere", dict(VALID["create_uv_sphere"], diameter_mm=0)),
            ("create_cylinder", dict(VALID["create_cylinder"], extra=1)),
        ]
        for operation, args in invalid:
            with self.subTest(operation=operation, args=args):
                with self.assertRaises(gate.GateError):
                    geometry.generate_mesh(operation, args)
        with self.assertRaisesRegex(gate.GateError, "unknown_operation"):
            geometry.generate_mesh("execute_python", {"code": "pass"})

    def test_invalid_meshes_are_rejected(self):
        mesh = geometry.generate_mesh("create_box", VALID["create_box"])
        bad_face = replace(mesh, faces=mesh.faces[:-1])
        with self.assertRaisesRegex(gate.GateError, "geometry_invalid"):
            geometry.validate_mesh_data(bad_face)
        reversed_face = replace(mesh, faces=(tuple(reversed(mesh.faces[0])),) + mesh.faces[1:])
        with self.assertRaisesRegex(gate.GateError, "geometry_invalid"):
            geometry.validate_mesh_data(reversed_face)
        wrong_dimensions = replace(mesh, expected_dimensions_mm=(20.0, 30.0, 41.0))
        with self.assertRaisesRegex(gate.GateError, "geometry_invalid"):
            geometry.validate_mesh_data(wrong_dimensions)

    def test_topology_budgets_are_respected(self):
        for operation, args in VALID.items():
            mesh = geometry.generate_mesh(operation, args)
            spec = importlib.import_module(pkg.__name__ + ".modeling_registry").get_spec(operation)
            self.assertLessEqual(len(mesh.vertices), spec.max_vertices)
            self.assertLessEqual(len(mesh.faces), spec.max_faces)

    def test_no_blender_or_transport_dependency(self):
        module = geometry
        self.assertFalse(hasattr(module, "bpy"))
        self.assertFalse(any(hasattr(module, name) for name in
            ("register", "unregister", "socket", "connect", "apply", "main")))


if __name__ == "__main__":
    unittest.main()
