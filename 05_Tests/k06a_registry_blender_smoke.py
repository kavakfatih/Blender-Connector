"""Run the pure K06a registry in Blender's embedded Python; no scene edits."""
import importlib
from pathlib import Path
import sys
import types

import bpy

ADDON = Path(__file__).resolve().parents[1] / "04_Blender_Addon" / "blender_connector"
package = types.ModuleType("bc_k06a_embedded")
package.__path__ = [str(ADDON)]
sys.modules[package.__name__] = package

registry = importlib.import_module(package.__name__ + ".modeling_registry")
gate = importlib.import_module(package.__name__ + ".write_gate")

assert bpy.app.version >= (4, 5, 0)
assert registry.operation_names() == (
    "create_box", "create_cone", "create_cylinder", "create_uv_sphere")
assert not hasattr(registry, "_SPECS")
assert len(registry.describe_operations()) == 4

payload = registry.validate_payload("create_cylinder", {
    "name": "K06A_Cylinder", "diameter_mm": 100, "height_mm": 20})
assert payload == {
    "schema_version": 1, "operation": "create_cylinder",
    "name": "K06A_Cylinder", "diameter_mm": 100.0, "height_mm": 20.0}

try:
    registry.validate_payload("execute_python", {"code": "pass"})
except gate.GateError as exc:
    assert str(exc) == "unknown_operation"
else:
    raise AssertionError("Unknown operation was accepted")

try:
    registry.validate_payload("create_box", {
        "name": "Bad", "width_mm": True, "depth_mm": 2, "height_mm": 3})
except gate.GateError as exc:
    assert str(exc) == "invalid_input"
else:
    raise AssertionError("Boolean dimension was accepted")

print("K06A_REGISTRY_BLENDER_OK", bpy.app.version_string)
