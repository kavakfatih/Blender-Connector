"""Actual factory headless Blender only; no tunnel, GUI, files or registration."""
import bpy
import json
import sys
sys.dont_write_bytecode = True
import uuid
from pathlib import Path
assert bpy.app.background and not bpy.data.filepath
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "04_Blender_Addon"))
from blender_connector.k02_host import K02Host
from blender_connector.write_gate import GateError

original = bpy.context.scene
def snapshot(scene):
    return [(o.as_pointer(), o.name, o.data.as_pointer(), tuple(o.location),
             tuple(o.rotation_euler), tuple(o.scale),
             tuple(tuple(v.co) for v in o.data.vertices) if o.type == "MESH" else ())
            for o in scene.objects]
baseline = snapshot(original)

class Clock:
    now = 0.0
    def __call__(self):
        return self.now

def error(code, fn):
    try:
        fn()
    except GateError as exc:
        assert str(exc) == code, (str(exc), code)
    else:
        raise AssertionError("expected " + code)

def start(cls=K02Host, clock=None):
    bpy.context.window.scene = original
    host = cls(bpy, clock) if clock is not None else cls(bpy)
    host.create_local()
    return host

def plan(host, name="BC_K02_Cylinder"):
    op = str(uuid.uuid4())
    return op, host.plan(dict(host.status(), request_id=op, name=name,
                              diameter_mm=100, height_mm=20))

def approve(host, op, p):
    host.approve_local(op, p["payload_hash"])

host = start()
op, p = plan(host)
assert not len(bpy.context.scene.objects)
error("approval_required", lambda: host.apply(op))
assert not len(bpy.context.scene.objects)
approve(host, op, p)
result = host.apply(op)
assert result["state"] == "applied"
assert result["result"]["measured_mm"] == [100, 100, 20]
assert host.status()["revision"] == 1
obj = bpy.context.scene.objects[0]
assert obj.get("bc_object_id") == result["result"]["object_id"]
assert uuid.UUID(obj["bc_object_id"]).version == 4
assert obj.get("bc_operation_id") == op
assert len(obj.data.vertices) == 128 and len(obj.data.polygons) == 66
assert all(abs(a*1000-b) < 0.01 for a,b in zip(obj.dimensions, [100,100,20]))
print("K02_MEASUREMENT", json.dumps({"version":bpy.app.version_string,
    "target_mm":[100,100,20], "world_vertex_extents_mm":result["result"]["measured_mm"],
    "bpy_dimensions_mm":[round(a*1000,4) for a in obj.dimensions],
    "vertices":len(obj.data.vertices),"edges":len(obj.data.edges),"faces":len(obj.data.polygons),
    "revision":host.status()["revision"]}, sort_keys=True))
assert host.apply(op) == result == host.operation_status(op)
assert len(bpy.context.scene.objects) == 1
error("single_object_limit", lambda: plan(host, "Other"))
assert snapshot(original) == baseline
first_id = obj["bc_object_id"]
obj.location.x = 0.01
error("wrong_scene", host.status)
error("write_disabled", lambda: host.apply(op))
host = start()
op, p = plan(host, "Cube")
approve(host, op, p)
error("name_collision", lambda: host.apply(op))
assert not len(bpy.context.scene.objects)
assert host.operation_status(op)["failure"]["rollback_verified"]
assert host.apply(op)["state"] == "outcome_unknown"
assert snapshot(original) == baseline
host = start()
op, p = plan(host, "BC_K02_Scale")
approve(host, op, p)
bpy.context.scene.unit_settings.scale_length = 0.001
error("wrong_scene", lambda: host.apply(op))
assert not len(bpy.context.scene.objects)
clock = Clock()
host = start(clock=clock)
op, p = plan(host, "BC_K02_Expired")
approve(host, op, p)
clock.now = 60
error("approval_expired", lambda: host.apply(op))
assert not len(bpy.context.scene.objects)
clock.now = 900
error("write_disabled", host.status)
assert not len(bpy.context.scene.objects)

class Broken(K02Host):
    def _validate_new(self, obj, payload, faces):
        raise RuntimeError("synthetic failure after link")

host = start(Broken)
op, p = plan(host, "BC_K02_Broken")
approve(host, op, p)
error("outcome_unknown", lambda: host.apply(op))
assert not len(bpy.context.scene.objects)
assert bpy.data.objects.get("BC_K02_Broken") is None
assert bpy.data.meshes.get("BC_K02_Broken_Mesh") is None
assert host.apply(op)["failure"]["rollback_verified"]
error("outcome_unknown", lambda: plan(host, "Another"))

class Slow(K02Host):
    def _validate_new(self, obj, payload, faces):
        measured = super()._validate_new(obj, payload, faces)
        self.clock.now += 2
        return measured

clock = Clock()
host = start(Slow, clock)
op, p = plan(host, "BC_K02_Timeout")
approve(host, op, p)
error("execution_timeout", lambda: host.apply(op))
assert not len(bpy.context.scene.objects)
assert bpy.data.objects.get("BC_K02_Timeout") is None
assert bpy.data.meshes.get("BC_K02_Timeout_Mesh") is None
assert host.apply(op)["state"] == "outcome_unknown"
# A second explicitly created synthetic session has a new UUID and does not
# adopt or re-execute the first operation.
old_op = obj["bc_operation_id"]
host = start()
error("unknown_operation", lambda: host.apply(old_op))
context = host.status()
op = str(uuid.uuid4())
p = dict(context, request_id=op, name="BC_K02_Second", diameter_mm=100, height_mm=20)
error("wrong_scene", lambda: host.plan(dict(p, session_id=str(uuid.uuid4()))))
error("stale_revision", lambda: host.plan(dict(p, revision=1)))
preview = host.plan(p)
error("conflict", lambda: host.approve_local(op, "0"*64))
error("conflict", lambda: host.plan(dict(p, height_mm=21)))
assert host.plan(p) == preview
approve(host, op, preview)
second = host.apply(op)
assert second["result"]["object_id"] != first_id
assert obj["bc_object_id"] == first_id and obj.location.x > 0
assert len(bpy.context.scene.objects) == 1
second_obj = bpy.context.scene.objects[0]
second_obj.data.vertices[0].co.x += 0.01
error("wrong_scene", host.status)
error("write_disabled", lambda: host.apply(op))

# Object and mesh name namespaces are both guarded; preserve a preexisting mesh.
host = start()
existing = bpy.data.meshes.new("BC_K02_MeshCollision_Mesh")
op, p = plan(host, "BC_K02_MeshCollision")
approve(host, op, p)
error("name_collision", lambda: host.apply(op))
assert bpy.data.meshes.get(existing.name) == existing
assert not len(bpy.context.scene.objects)

# No mutation on an invalidated scene or injected unowned root object.
host = start()
op, p = plan(host, "BC_K02_WrongScene")
approve(host, op, p)
bpy.context.window.scene = original
error("wrong_scene", lambda: host.apply(op))
assert snapshot(original) == baseline

host = start()
op, p = plan(host, "BC_K02_Unexpected")
approve(host, op, p)
intruder = bpy.data.objects.new("BC_K02_Unexpected_Root", None)
bpy.context.scene.collection.objects.link(intruder)
error("wrong_scene", lambda: host.apply(op))
assert list(bpy.context.scene.objects) == [intruder]

clock = Clock()
host = start(clock=clock)
op, p = plan(host, "BC_K02_ExpiredPlan")
clock.now = 60
error("approval_required", lambda: approve(host, op, p))
error("approval_expired", lambda: host.apply(op))
assert not len(bpy.context.scene.objects)

# Inject an unconfirmed rollback, not an actual Blender remove API failure.
# The partial object remains isolated in this disposable factory process,
# while all further operations are denied, without any global undo.
class Unconfirmed(Broken):
    def _rollback(self, obj, mesh):
        return False

host = start(Unconfirmed)
op, p = plan(host, "BC_K02_RollbackUnconfirmed")
approve(host, op, p)
error("outcome_unknown", lambda: host.apply(op))
assert len(bpy.context.scene.objects) == 1
error("write_disabled", host.status)
error("write_disabled", lambda: host.apply(op))
error("fresh_host_required", host.create_local)
assert snapshot(original) == baseline
print("K02A_REAL_BLENDER_CYLINDER_OK", bpy.app.version_string)
print("K02D_REAL_BLENDER_NEGATIVE_CASES_OK", bpy.app.version_string)
