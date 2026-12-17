"""K06c typed transform planning tests; no bpy, scene or transport."""
from dataclasses import replace
import importlib
from pathlib import Path
import sys
import types
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1] / "04_Blender_Addon" / "blender_connector"
pkg = types.ModuleType("k06c_transform_candidate")
pkg.__path__ = [str(ROOT)]
sys.modules[pkg.__name__] = pkg
planner = importlib.import_module(pkg.__name__ + ".transform_planner")
gate = importlib.import_module(pkg.__name__ + ".write_gate")


def snapshot(**changes):
    values = dict(
        object_id=str(uuid.uuid4()),
        collection_id=str(uuid.uuid4()),
        revision=1,
        mesh_signature="a" * 64,
        local_dimensions_mm=(20.0, 30.0, 40.0),
        location_mm=(0.0, 0.0, 0.0),
        rotation_deg=(0.0, 0.0, 0.0),
        scale=(1.0, 1.0, 1.0),
        object_tag_valid=True,
        collection_tag_valid=True,
        revision_tag_valid=True,
        collection_count=1,
        collection_users=1,
        object_users=1,
        mesh_users=1,
        is_scene_object=True,
        is_mesh=True,
        is_library_linked=False,
        has_parent=False,
        modifier_count=0,
        constraint_count=0,
        has_animation=False,
        has_shape_keys=False,
        material_count=0,
        in_object_mode=True,
        origin_centered=True,
    )
    values.update(changes)
    return planner.OwnedObjectSnapshot(**values)


def args(state, operation, request_id=None, **fields):
    return {
        "request_id": request_id or str(uuid.uuid4()),
        "object_id": state.object_id,
        "expected_revision": state.revision,
        **fields,
    }


class TransformPlannerTests(unittest.TestCase):
    def test_exact_typed_operation_allowlist(self):
        self.assertEqual(planner.transform_names(),
                         ("set_rotation", "set_scale", "set_translation"))
        self.assertEqual(len(planner.describe_transform_operations()), 3)
        with self.assertRaisesRegex(gate.GateError, "unknown_operation"):
            planner.validate_transform_payload("execute_python", {"code": "pass"})

    def test_translation_is_absolute_world_position(self):
        state = snapshot()
        plan = planner.plan_transform("set_translation", args(
            state, "set_translation", x_mm=120, y_mm=-80, z_mm=25), state)
        self.assertEqual(plan.target_location_mm, (120.0, -80.0, 25.0))
        self.assertEqual(plan.target_rotation_deg, (0.0, 0.0, 0.0))
        self.assertEqual(plan.target_scale, (1.0, 1.0, 1.0))
        self.assertEqual(plan.world_dimensions_mm, (20.0, 30.0, 40.0))
        self.assertEqual(plan.next_revision, 2)

    def test_xyz_rotation_updates_world_aabb(self):
        state = snapshot()
        plan = planner.plan_transform("set_rotation", args(
            state, "set_rotation", x_deg=0, y_deg=0, z_deg=90), state)
        self.assertEqual(plan.target_rotation_deg, (0.0, 0.0, 90.0))
        self.assertEqual(plan.world_dimensions_mm, (30.0, 20.0, 40.0))

    def test_scale_is_absolute_positive_local_factor(self):
        state = snapshot()
        plan = planner.plan_transform("set_scale", args(
            state, "set_scale", scale_x=2, scale_y=0.5, scale_z=1), state)
        self.assertEqual(plan.target_scale, (2.0, 0.5, 1.0))
        self.assertEqual(plan.world_dimensions_mm, (40.0, 15.0, 40.0))

    def test_combined_rotation_and_scale_extents(self):
        state = snapshot(rotation_deg=(0.0, 0.0, 90.0), scale=(2.0, 1.0, 0.5))
        self.assertEqual(
            planner.world_dimensions_mm(state.local_dimensions_mm,
                                        state.rotation_deg, state.scale),
            (30.0, 40.0, 20.0))

    def test_object_and_revision_binding(self):
        state = snapshot()
        wrong = str(uuid.uuid4())
        with self.assertRaisesRegex(gate.GateError, "wrong_object"):
            planner.plan_transform("set_translation", {
                "request_id": str(uuid.uuid4()), "object_id": wrong,
                "expected_revision": 1, "x_mm": 0, "y_mm": 0, "z_mm": 0}, state)
        with self.assertRaisesRegex(gate.GateError, "stale_revision"):
            planner.plan_transform("set_translation", {
                "request_id": str(uuid.uuid4()), "object_id": state.object_id,
                "expected_revision": 2, "x_mm": 0, "y_mm": 0, "z_mm": 0}, state)

    def test_ownership_contract_fails_closed(self):
        state = snapshot()
        for change in (
            {"object_tag_valid": False}, {"collection_tag_valid": False},
            {"revision_tag_valid": False}, {"collection_count": 2},
            {"collection_users": 2}, {"object_users": 2}, {"mesh_users": 2},
            {"is_library_linked": True}, {"has_parent": True},
            {"modifier_count": 1}, {"constraint_count": 1},
            {"has_animation": True}, {"has_shape_keys": True},
            {"material_count": 1}, {"in_object_mode": False},
            {"origin_centered": False},
        ):
            with self.subTest(change=change):
                with self.assertRaisesRegex(gate.GateError, "ownership_violation"):
                    planner.plan_transform("set_translation", args(
                        state, "set_translation", x_mm=1, y_mm=2, z_mm=3),
                        replace(state, **change))

    def test_invalid_transform_values_fail_closed(self):
        state = snapshot()
        invalid = (
            ("set_translation", {"x_mm": 10001, "y_mm": 0, "z_mm": 0}),
            ("set_translation", {"x_mm": True, "y_mm": 0, "z_mm": 0}),
            ("set_rotation", {"x_deg": 361, "y_deg": 0, "z_deg": 0}),
            ("set_rotation", {"x_deg": float("nan"), "y_deg": 0, "z_deg": 0}),
            ("set_scale", {"scale_x": 0, "scale_y": 1, "scale_z": 1}),
            ("set_scale", {"scale_x": -1, "scale_y": 1, "scale_z": 1}),
            ("set_scale", {"scale_x": 11, "scale_y": 1, "scale_z": 1}),
        )
        for operation, fields in invalid:
            with self.subTest(operation=operation, fields=fields):
                with self.assertRaises(gate.GateError):
                    planner.plan_transform(operation, args(
                        state, operation, **fields), state)

    def test_world_extent_guard_rejects_rotation_and_scale_overflow(self):
        state = snapshot(local_dimensions_mm=(1000.0, 1000.0, 100.0))
        with self.assertRaisesRegex(gate.GateError, "transform_out_of_bounds"):
            planner.plan_transform("set_rotation", args(
                state, "set_rotation", x_deg=0, y_deg=0, z_deg=45), state)
        with self.assertRaisesRegex(gate.GateError, "transform_out_of_bounds"):
            planner.plan_transform("set_scale", args(
                state, "set_scale", scale_x=2, scale_y=1, scale_z=1), state)

    def test_plan_hash_is_deterministic_and_payload_sensitive(self):
        state = snapshot()
        request = str(uuid.uuid4())
        first = planner.plan_transform("set_translation", args(
            state, "set_translation", request_id=request,
            x_mm=10, y_mm=20, z_mm=30), state)
        second = planner.plan_transform("set_translation", args(
            state, "set_translation", request_id=request,
            x_mm=10, y_mm=20, z_mm=30), state)
        changed = planner.plan_transform("set_translation", args(
            state, "set_translation", request_id=request,
            x_mm=11, y_mm=20, z_mm=30), state)
        self.assertEqual(first, second)
        self.assertNotEqual(first.plan_hash, changed.plan_hash)

    def test_post_apply_snapshot_verification(self):
        state = snapshot()
        plan = planner.plan_transform("set_rotation", args(
            state, "set_rotation", x_deg=0, y_deg=0, z_deg=90), state)
        applied = replace(
            state, revision=plan.next_revision,
            rotation_deg=plan.target_rotation_deg)
        self.assertTrue(planner.verify_applied_snapshot(plan, applied))
        with self.assertRaisesRegex(gate.GateError, "commit_mismatch"):
            planner.verify_applied_snapshot(plan, replace(
                applied, mesh_signature="b" * 64))
        with self.assertRaisesRegex(gate.GateError, "commit_mismatch"):
            planner.verify_applied_snapshot(plan, replace(
                applied, revision=plan.expected_revision))

    def test_no_blender_or_transport_dependency(self):
        self.assertFalse(any(hasattr(planner, name) for name in
            ("bpy", "register", "unregister", "socket", "connect", "apply", "main")))


if __name__ == "__main__":
    unittest.main()
