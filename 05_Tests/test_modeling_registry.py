"""K06a pure schema tests; no bpy, MCP transport, or geometry execution."""
import importlib
from pathlib import Path
import sys
import types
import unittest

ROOT = Path(__file__).resolve().parents[1] / "04_Blender_Addon" / "blender_connector"
pkg = types.ModuleType("k06_registry_candidate")
pkg.__path__ = [str(ROOT)]
sys.modules[pkg.__name__] = pkg
registry = importlib.import_module(pkg.__name__ + ".modeling_registry")
gate = importlib.import_module(pkg.__name__ + ".write_gate")


VALID = {
    "create_box": {"name": "Box_01", "width_mm": 20, "depth_mm": 30, "height_mm": 40},
    "create_cylinder": {"name": "Cylinder_01", "diameter_mm": 100, "height_mm": 20},
    "create_cone": {"name": "Cone_01", "base_diameter_mm": 100,
                    "top_diameter_mm": 0, "height_mm": 50},
    "create_uv_sphere": {"name": "Sphere_01", "diameter_mm": 50},
}


class ModelingRegistryTests(unittest.TestCase):
    def rejected(self, operation, args, code="invalid_input"):
        with self.assertRaises(gate.GateError) as error:
            registry.validate_payload(operation, args)
        self.assertEqual(str(error.exception), code)

    def test_exact_allowlist_and_topology_budgets(self):
        self.assertEqual(registry.operation_names(), (
            "create_box", "create_cone", "create_cylinder", "create_uv_sphere"))
        catalog = {row["name"]: row for row in registry.describe_operations()}
        self.assertEqual(catalog["create_box"]["topology_budget"],
                         {"max_vertices": 8, "max_faces": 6})
        self.assertEqual(catalog["create_cylinder"]["fixed_parameters"], {"segments": 64})
        self.assertEqual(catalog["create_cone"]["fixed_parameters"], {"segments": 64})
        self.assertEqual(catalog["create_uv_sphere"]["fixed_parameters"],
                         {"segments": 32, "rings": 16})
        self.assertEqual(catalog["create_uv_sphere"]["topology_budget"],
                         {"max_vertices": 482, "max_faces": 512})

    def test_valid_payloads_are_canonical_and_detached(self):
        for operation, args in VALID.items():
            with self.subTest(operation=operation):
                payload = registry.validate_payload(operation, args)
                self.assertEqual(payload["schema_version"], 1)
                self.assertEqual(payload["operation"], operation)
                self.assertEqual(payload["name"], args["name"])
                for key, value in args.items():
                    if key != "name":
                        self.assertIs(type(payload[key]), float)
                        self.assertEqual(payload[key], float(value))
                payload["name"] = "caller_mutation"
                self.assertEqual(registry.validate_payload(operation, args)["name"], args["name"])

    def test_integer_and_float_inputs_canonicalize_identically(self):
        a = registry.validate_payload("create_cylinder", VALID["create_cylinder"])
        b = registry.validate_payload("create_cylinder",
            {"name": "Cylinder_01", "diameter_mm": 100.0, "height_mm": 20.0})
        self.assertEqual(a, b)

    def test_exact_required_fields_only(self):
        args = dict(VALID["create_box"])
        self.rejected("create_box", {k: v for k, v in args.items() if k != "height_mm"})
        self.rejected("create_box", dict(args, extra=1))
        self.rejected("create_box", [])
        self.rejected("create_box", {1: "bad"})
        self.rejected("create_box", dict(args, width_mm=True))

    def test_name_is_bounded_ascii_identifier(self):
        for name in ("", "two words", "x\n", "a" * 41, "çizim", "../Cube"):
            self.rejected("create_box", dict(VALID["create_box"], name=name))
        self.assertEqual(registry.validate_payload(
            "create_box", dict(VALID["create_box"], name="A_1-b"))["name"], "A_1-b")

    def test_numeric_bounds_are_inclusive(self):
        args = {"name": "Box", "width_mm": 1, "depth_mm": 1000, "height_mm": 1.0}
        self.assertEqual(registry.validate_payload("create_box", args)["depth_mm"], 1000.0)
        cone = {"name": "Cone", "base_diameter_mm": 1, "top_diameter_mm": 0,
                "height_mm": 1000}
        self.assertEqual(registry.validate_payload("create_cone", cone)["top_diameter_mm"], 0.0)

    def test_rejects_bool_nonfinite_and_out_of_range(self):
        for value in (True, False, None, "10", float("nan"), float("inf"),
                      float("-inf"), 0, 1001, 10**400):
            self.rejected("create_cylinder",
                {"name": "C", "diameter_mm": value, "height_mm": 20})

    def test_unknown_operations_fail_closed(self):
        self.rejected("execute_python", {"code": "pass"}, "unknown_operation")
        self.rejected("Create_Cylinder", VALID["create_cylinder"], "unknown_operation")
        self.rejected(None, {}, "unknown_operation")

    def test_registry_is_immutable_and_catalog_is_detached(self):
        self.assertFalse(hasattr(registry, "_SPECS"))
        with self.assertRaises(TypeError):
            registry.REGISTRY["execute_python"] = registry.REGISTRY["create_box"]
        first = registry.describe_operations()
        first[1]["fixed_parameters"]["segments"] = 999
        second = registry.describe_operations()
        cone = next(row for row in second if row["name"] == "create_cone")
        self.assertEqual(cone["fixed_parameters"]["segments"], 64)

    def test_no_mutation_or_remote_registration_symbols(self):
        self.assertFalse(any(hasattr(registry, name) for name in
            ("bpy", "register", "apply", "execute", "socket", "main")))


if __name__ == "__main__":
    unittest.main()
