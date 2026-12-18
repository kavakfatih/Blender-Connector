"""K06c transform planner parity with Blender XYZ object transforms.

Only a temporary box/object/collection is created in factory-startup memory.
No MCP, network, file, save, render or external scene is involved.
"""
import hashlib
import importlib
import json
import math
from pathlib import Path
import sys
import types
import uuid

import bpy

assert bpy.app.background and not bpy.data.filepath
assert bpy.app.version >= (4, 5, 0)
root = Path(__file__).resolve().parents[1] / "04_Blender_Addon" / "blender_connector"
package = types.ModuleType("bc_k06c_embedded")
package.__path__ = [str(root)]
sys.modules[package.__name__] = package
geometry = importlib.import_module(package.__name__ + ".primitive_geometry")
planner = importlib.import_module(package.__name__ + ".transform_planner")
gate = importlib.import_module(package.__name__ + ".write_gate")

scene = bpy.context.scene
baseline = {
    "objects": tuple(obj.as_pointer() for obj in scene.objects),
    "children": tuple(collection.as_pointer() for collection in scene.collection.children),
    "object_count": len(bpy.data.objects),
    "mesh_count": len(bpy.data.meshes),
    "collection_count": len(bpy.data.collections),
    "scene_count": len(bpy.data.scenes),
    "filepath": bpy.data.filepath,
}
collection = mesh = obj = None


def signature(data):
    payload = {
        "vertices": [[round(float(value), 9) for value in vertex.co]
                     for vertex in data.vertices],
        "faces": [list(poly.vertices) for poly in data.polygons],
    }
    return hashlib.sha256(json.dumps(
        payload, sort_keys=True, separators=(",", ":")).encode("ascii")).hexdigest()


def snapshot(revision, object_id, collection_id):
    coords = [tuple(vertex.co) for vertex in mesh.vertices]
    dimensions = tuple(round(
        (max(vertex[axis] for vertex in coords)
         - min(vertex[axis] for vertex in coords)) * 1000.0, 4)
        for axis in range(3))
    center = tuple(
        (max(vertex[axis] for vertex in coords)
         + min(vertex[axis] for vertex in coords)) / 2.0
        for axis in range(3))
    return planner.OwnedObjectSnapshot(
        object_id=object_id,
        collection_id=collection_id,
        revision=revision,
        mesh_signature=signature(mesh),
        local_dimensions_mm=dimensions,
        location_mm=tuple(float(value) * 1000.0 for value in obj.location),
        rotation_deg=tuple(math.degrees(float(value)) for value in obj.rotation_euler),
        scale=tuple(float(value) for value in obj.scale),
        object_tag_valid=(obj.get("bc_object_id") == object_id
                          and obj.get("bc_collection_id") == collection_id),
        collection_tag_valid=(collection.get("bc_collection_id") == collection_id
                              and collection.get("bc_collection_role") == "owned"),
        revision_tag_valid=(obj.get("bc_revision") == revision),
        collection_count=len(obj.users_collection),
        collection_users=collection.users,
        object_users=obj.users,
        mesh_users=mesh.users,
        is_scene_object=(obj.name in scene.objects),
        is_mesh=(obj.type == "MESH"),
        is_library_linked=(obj.library is not None or mesh.library is not None),
        has_parent=(obj.parent is not None),
        modifier_count=len(obj.modifiers),
        constraint_count=len(obj.constraints),
        has_animation=(obj.animation_data is not None or mesh.animation_data is not None),
        has_shape_keys=(mesh.shape_keys is not None),
        material_count=len(mesh.materials),
        in_object_mode=(obj.mode == "OBJECT"),
        origin_centered=all(abs(value) <= 1e-6 for value in center),
    )


def world_extents():
    coords = [tuple(obj.matrix_world @ vertex.co) for vertex in mesh.vertices]
    return tuple(round(
        (max(vertex[axis] for vertex in coords)
         - min(vertex[axis] for vertex in coords)) * 1000.0, 4)
        for axis in range(3))


def assert_error(code, function):
    try:
        function()
    except gate.GateError as exc:
        assert str(exc) == code, (str(exc), code)
    else:
        raise AssertionError("Expected " + code)


try:
    collection_id = str(uuid.uuid4())
    object_id = str(uuid.uuid4())
    collection = bpy.data.collections.new("K06C_Temporary_Owned")
    collection["bc_collection_id"] = collection_id
    collection["bc_collection_role"] = "owned"
    scene.collection.children.link(collection)

    data = geometry.generate_mesh("create_box", {
        "name": "K06C_Box", "width_mm": 20, "depth_mm": 30, "height_mm": 40})
    mesh = bpy.data.meshes.new("K06C_Temporary_Mesh")
    mesh.from_pydata(data.vertices, [], data.faces)
    mesh.update(calc_edges=True)
    assert mesh.validate(verbose=False) is False
    obj = bpy.data.objects.new("K06C_Temporary_Object", mesh)
    obj["bc_object_id"] = object_id
    obj["bc_collection_id"] = collection_id
    obj["bc_revision"] = 1
    collection.objects.link(obj)
    obj.rotation_mode = "XYZ"
    bpy.context.view_layer.update()

    state = snapshot(1, object_id, collection_id)
    assert planner.world_dimensions_mm(
        state.local_dimensions_mm, state.rotation_deg, state.scale) == (20.0, 30.0, 40.0)

    operations = (
        ("set_translation", {"x_mm": 120, "y_mm": -80, "z_mm": 25}),
        ("set_rotation", {"x_deg": 0, "y_deg": 0, "z_deg": 90}),
        ("set_scale", {"scale_x": 1.5, "scale_y": 0.75, "scale_z": 1.0}),
        ("set_rotation", {"x_deg": 25, "y_deg": -30, "z_deg": 45}),
    )
    results = []
    revision = 1
    for operation, fields in operations:
        request_id = str(uuid.uuid4())
        args = {
            "request_id": request_id,
            "object_id": object_id,
            "expected_revision": revision,
            **fields,
        }
        plan = planner.plan_transform(operation, args, state)
        obj.location = tuple(value / 1000.0 for value in plan.target_location_mm)
        obj.rotation_euler = tuple(math.radians(value)
                                   for value in plan.target_rotation_deg)
        obj.scale = plan.target_scale
        revision = plan.next_revision
        obj["bc_revision"] = revision
        bpy.context.view_layer.update()

        actual = snapshot(revision, object_id, collection_id)
        assert planner.verify_applied_snapshot(plan, actual), (
            operation, actual.rotation_deg, plan.target_rotation_deg,
            actual.location_mm, plan.target_location_mm,
            actual.scale, plan.target_scale)
        measured = world_extents()
        assert all(abs(a - b) <= planner.LOCATION_TOL_MM
                   for a, b in zip(measured, plan.world_dimensions_mm)), (
                       operation, measured, plan.world_dimensions_mm)
        results.append({
            "operation": operation,
            "revision": revision,
            "location_mm": list(actual.location_mm),
            "rotation_deg": list(actual.rotation_deg),
            "scale": list(actual.scale),
            "world_dimensions_mm": list(measured),
            "plan_hash": plan.plan_hash,
        })
        state = actual

    assert_error("stale_revision", lambda: planner.plan_transform(
        "set_translation", {
            "request_id": str(uuid.uuid4()), "object_id": object_id,
            "expected_revision": revision - 1, "x_mm": 0, "y_mm": 0, "z_mm": 0},
        state))
    assert_error("ownership_violation", lambda: planner.plan_transform(
        "set_translation", {
            "request_id": str(uuid.uuid4()), "object_id": object_id,
            "expected_revision": revision, "x_mm": 0, "y_mm": 0, "z_mm": 0},
        planner.OwnedObjectSnapshot(**{
            **state.__dict__, "modifier_count": 1})))

    print("K06C_BLENDER_TRANSFORM_OK", bpy.app.version_string,
          json.dumps(results, sort_keys=True))
finally:
    if obj is not None and bpy.data.objects.get(obj.name) is not None:
        bpy.data.objects.remove(obj, do_unlink=True)
    if mesh is not None and bpy.data.meshes.get(mesh.name) is not None and mesh.users == 0:
        bpy.data.meshes.remove(mesh)
    if collection is not None and bpy.data.collections.get(collection.name) is not None:
        if collection.name in scene.collection.children:
            scene.collection.children.unlink(collection)
        bpy.data.collections.remove(collection)

assert tuple(obj.as_pointer() for obj in scene.objects) == baseline["objects"]
assert tuple(item.as_pointer() for item in scene.collection.children) == baseline["children"]
assert len(bpy.data.objects) == baseline["object_count"]
assert len(bpy.data.meshes) == baseline["mesh_count"]
assert len(bpy.data.collections) == baseline["collection_count"]
assert len(bpy.data.scenes) == baseline["scene_count"]
assert bpy.data.filepath == baseline["filepath"]
