"""K06d factory-startup real Blender transaction smoke, no network or save."""
import importlib
import json
from pathlib import Path
import sys
import types
import uuid

import bpy

assert bpy.app.background and not bpy.data.filepath
root = Path(__file__).resolve().parents[1] / "04_Blender_Addon" / "blender_connector"
package = types.ModuleType("bc_k06d_embedded")
package.__path__ = [str(root)]
sys.modules[package.__name__] = package
host_module = importlib.import_module(package.__name__ + ".offline_batch_host")
gate = importlib.import_module(package.__name__ + ".write_gate")
scene = bpy.context.scene


def uid():
    return str(uuid.uuid4())


def new(operation, **args):
    operation_id = uid()
    if operation.startswith("set_"):
        args["request_id"] = operation_id
    return {"operation_id": operation_id, "operation": operation, "args": args}


def expect(code, call):
    try:
        call()
    except gate.GateError as exc:
        assert str(exc) == code, (code, str(exc))
    else:
        raise AssertionError("expected " + code)


def fingerprint():
    return {
        obj.as_pointer(): (obj.name, tuple(obj.location), tuple(obj.rotation_euler),
                           tuple(obj.scale), tuple(c.as_pointer() for c in obj.users_collection),
                           obj.data.as_pointer() if obj.data else None)
        for obj in scene.objects
    }


baseline = fingerprint()
baseline_meshes = {mesh.as_pointer() for mesh in bpy.data.meshes}
baseline_collections = {c.as_pointer() for c in bpy.data.collections}
baseline_scenes = {s.as_pointer() for s in bpy.data.scenes}


def prepare_approve(host, step):
    op_id = step["operation_id"]
    preview = host.prepare_local(op_id)
    expect("conflict", lambda: host.approve_local(op_id, "0"*64))
    host.approve_local(op_id, preview["approval_hash"])
    return preview


def run_step(host, step):
    op_id = step["operation_id"]
    preview = prepare_approve(host, step)
    result = host.execute_local(op_id)
    assert result["state"] == "applied" and result["execute"]
    assert not host.execute_local(op_id)["execute"]
    assert all(abs(a-b) <= 0.01 for a,b in zip(
        result["measured_world_dimensions_mm"], preview["world_dimensions_mm"]))
    return preview, result


def check_baseline():
    current = fingerprint()
    assert {key: current[key] for key in baseline} == baseline
    assert {s.as_pointer() for s in bpy.data.scenes} == baseline_scenes
    assert not bpy.data.filepath


try:
    box = new("create_box", name="K06D_Box", width_mm=20, depth_mm=30, height_mm=40)
    cyl = new("create_cylinder", name="K06D_Cylinder", diameter_mm=100, height_mm=20)
    cone = new("create_cone", name="K06D_Cone", base_diameter_mm=50,
               top_diameter_mm=0, height_mm=40)
    sphere = new("create_uv_sphere", name="K06D_Sphere", diameter_mm=35)
    translate = new("set_translation", object_id=box["operation_id"], expected_revision=1,
                    x_mm=120, y_mm=-80, z_mm=25)
    rotate = new("set_rotation", object_id=cyl["operation_id"], expected_revision=1,
                 x_deg=25, y_deg=-30, z_deg=45)
    scale = new("set_scale", object_id=box["operation_id"], expected_revision=2,
                scale_x=1.5, scale_y=0.75, scale_z=1)
    rotate_sphere = new("set_rotation", object_id=sphere["operation_id"], expected_revision=1,
                        x_deg=25, y_deg=-30, z_deg=45)
    steps = [box, cyl, cone, sphere, translate, rotate, scale, rotate_sphere]
    host = host_module.OfflineBatchHost(uid(), steps)
    expect("busy", lambda: host_module.OfflineBatchHost(uid(), [box]))
    expect("approval_required", lambda: host.execute_local(box["operation_id"]))
    expect("out_of_order", lambda: host.prepare_local(cyl["operation_id"]))
    evidence = []
    for step in steps:
        preview, result = run_step(host, step)
        evidence.append({"operation": step["operation"], "object_id": preview["object_id"],
                         "dimensions_mm": result["measured_world_dimensions_mm"],
                         "revision": preview["collection_revision"]})
        check_baseline()
    assert host.status_local()["state"] == "applied"
    assert host.status_local()["revision"] == 8
    collection = host._collection()
    assert len(collection.objects) == 4
    assert len(collection.objects["K06D_Box"].data.vertices) == 8
    assert tuple(collection.objects["K06D_Box"].scale) == (1.5, .75, 1.)
    assert abs(collection.objects["K06D_Box"].location.x * 1000 - 120) < .01
    # Rotated non-box dimensions are actual vertex extents, not rotated box AABB.
    assert max(evidence[5]["dimensions_mm"]) < 120
    assert max(evidence[7]["dimensions_mm"]) < 36

    collision = new("create_box", name="K06D_Box", width_mm=2, depth_mm=2, height_mm=2)
    h2 = host_module.OfflineBatchHost(uid(), [collision])
    expect("name_collision", lambda: h2.prepare_local(collision["operation_id"]))
    assert len(h2._collection().objects) == 0
    h2.revoke_local()

    item = new("create_box", name="K06D_Stale", width_mm=10, depth_mm=10, height_mm=10)
    move = new("set_translation", object_id=item["operation_id"], expected_revision=1,
               x_mm=40, y_mm=0, z_mm=0)
    h3 = host_module.OfflineBatchHost(uid(), [item, move])
    run_step(h3, item)
    prepare_approve(h3, move)
    obj = h3._collection().objects["K06D_Stale"]
    obj.location.x = .01  # Synthetic out-of-band local modification before claim.
    expect("wrong_scene", lambda: h3.execute_local(move["operation_id"]))
    assert h3.status_local()["state"] == "partial"
    assert abs(obj.location.x - .01) < 1e-7
    check_baseline()

    # A foreign mesh added to the owned collection is rejected before mutation.
    item = new("create_box", name="K06D_ForeignTest", width_mm=4, depth_mm=4, height_mm=4)
    h4 = host_module.OfflineBatchHost(uid(), [item])
    foreign = bpy.data.objects.new("K06D_Foreign", bpy.data.meshes.new("K06D_Foreign_mesh"))
    h4._collection().objects.link(foreign)
    expect("ownership_violation", lambda: h4.prepare_local(item["operation_id"]))
    assert h4.status_local()["state"] == "stopped"
    check_baseline()

    # Fault injection in the test harness only: actual write then lost completion.
    item = new("create_cylinder", name="K06D_Unknown", diameter_mm=40, height_mm=5)
    later = new("create_box", name="K06D_MustNotRun", width_mm=4, depth_mm=4, height_mm=4)
    h5 = host_module.OfflineBatchHost(uid(), [item, later])
    prepare_approve(h5, item)
    real_apply = h5._apply
    def injected_failure(operation, row):
        real_apply(operation, row)
        raise RuntimeError("synthetic post-write failure")
    h5._apply = injected_failure
    expect("outcome_unknown", lambda: h5.execute_local(item["operation_id"]))
    status = h5.status_local()
    assert status["state"] == "outcome_unknown"
    assert [s["state"] for s in status["steps"]] == ["outcome_unknown", "skipped"]
    assert len(h5._collection().objects) == 1
    expect("outcome_unknown", lambda: h5.execute_local(item["operation_id"]))
    expect("outcome_unknown", lambda: host_module.OfflineBatchHost(uid(), [later]))
    assert bpy.data.objects.get("K06D_MustNotRun") is None
    check_baseline()
    print("K06D_BLENDER_BATCH_OK", bpy.app.version_string, json.dumps(evidence, sort_keys=True))
    print("K06D_BLENDER_FAULT_LOCK_OK", bpy.app.version_string, json.dumps(status["steps"]))
finally:
    # Cleanup belongs only to the trusted synthetic test harness, not the host.
    for obj in list(scene.objects):
        if obj.as_pointer() not in baseline:
            bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        if mesh.as_pointer() not in baseline_meshes:
            assert mesh.users == 0
            bpy.data.meshes.remove(mesh)
    for coll in list(bpy.data.collections):
        if coll.as_pointer() not in baseline_collections:
            assert len(coll.objects) == 0
            bpy.data.collections.remove(coll)

check_baseline()
assert set(fingerprint()) == set(baseline)
assert {m.as_pointer() for m in bpy.data.meshes} == baseline_meshes
assert {c.as_pointer() for c in bpy.data.collections} == baseline_collections
print("K06D_BLENDER_CLEANUP_OK", bpy.app.version_string)
