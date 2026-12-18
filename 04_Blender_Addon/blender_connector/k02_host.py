"""K02a offline headless-only geometry candidate. Never register or pair it.

One successful cylinder per dedicated synthetic scene/session. No MCP exposure,
operators, file IO or general execution. K01 runtime and gate remain unchanged.
"""
import math
import time
import uuid
from .pilot_host import PilotHost
from .write_gate import WriteGate, GateError, cylinder_payload, fail

SEGMENTS = 64
TOL_MM = 0.01
SESSION_TTL = 900.0
EXECUTION_BUDGET = 1.0


def cylinder_geometry(payload):
    p = cylinder_payload(payload)
    r, z = p["diameter_mm"] / 2000, p["height_mm"] / 2000
    vertices = [(r * math.cos(2 * math.pi * i / SEGMENTS),
                 r * math.sin(2 * math.pi * i / SEGMENTS), level)
                for level in (-z, z) for i in range(SEGMENTS)]
    faces = [tuple(reversed(range(SEGMENTS))), tuple(range(SEGMENTS, 2 * SEGMENTS))]
    for i in range(SEGMENTS):
        j = (i + 1) % SEGMENTS
        faces.append((i, j, j + SEGMENTS, i + SEGMENTS))
    return vertices, faces


def measure_vertices(vertices, payload):
    """Check every vertex, radial and axial geometry, not just a bounding box."""
    expected, _ = cylinder_geometry(payload)
    if len(vertices) != len(expected):
        fail("geometry_invalid")
    for actual, target in zip(vertices, expected):
        if len(actual) != 3 or any(not math.isfinite(v) for v in actual):
            fail("geometry_invalid")
        if math.dist(actual, target) * 1000 > TOL_MM:
            fail("geometry_invalid")
    measured = [(max(v[i] for v in vertices) - min(v[i] for v in vertices)) * 1000
                for i in range(3)]
    wanted = [payload["diameter_mm"], payload["diameter_mm"], payload["height_mm"]]
    if any(abs(a - b) > TOL_MM for a, b in zip(measured, wanted)):
        fail("geometry_invalid")
    return [round(v, 4) for v in measured]


def mesh_signature(obj):
    mesh = obj.data
    return (obj.name, mesh.name, mesh.as_pointer(),
            tuple(tuple(v.co) for v in mesh.vertices),
            tuple(tuple(p.vertices) for p in mesh.polygons),
            tuple(tuple(e.vertices) for e in mesh.edges),
            tuple(tuple(row) for row in obj.matrix_world),
            tuple(obj.location), tuple(obj.rotation_euler), tuple(obj.scale),
            tuple(obj.delta_location), tuple(obj.delta_rotation_euler), tuple(obj.delta_scale),
            obj.rotation_mode, obj.get("bc_object_id"), obj.get("bc_operation_id"))


class K02Host(PilotHost):
    def __init__(self, bpy, clock=time.monotonic):
        super().__init__(bpy)
        self._check_mode(bpy)
        self.clock = clock
        self.gate = WriteGate(clock)
        self._expires = None
        self._created = False
        self._owned = None
        self._signature = None
        self._result = None
        self._failure = None
        self._revision = 0

    @staticmethod
    def _check_mode(bpy):
        if not bpy.app.background:
            fail("offline_only")

    def create_local(self):
        self._thread()
        self._check_mode(self.bpy)
        if self._created:
            fail("fresh_host_required")
        self._created = True
        self._expires = self.clock() + SESSION_TTL
        # Parent creates a new isolated, empty unsaved scene and collection.
        return super().create_local()

    def _context(self):
        self._thread()
        if self.binding is None:
            fail("write_disabled")
        if self._expires is None or self.clock() >= self._expires:
            self.revoke_local()
            fail("write_disabled")
        sp, cp, wp, sid, cid = self.binding
        try:
            window = self._window()
            scene = window.scene
            children = scene.collection.children
            safe = (window.as_pointer() == wp and scene.as_pointer() == sp
                    and self.bpy.context.scene.as_pointer() == sp
                    and len(children) == 1 and children[0].as_pointer() == cp
                    and not len(scene.collection.objects) and not len(children[0].children)
                    and children[0].users == 1
                    and scene.library is None and children[0].library is None
                    and scene.unit_settings.system == "METRIC"
                    and scene.unit_settings.scale_length == 1.0)
            if safe:
                objects = children[0].objects
                if self._owned is None:
                    safe = not objects and not len(scene.objects)
                else:
                    obj = self._owned
                    safe = (len(objects) == len(scene.objects) == 1
                            and objects[0].as_pointer() == obj.as_pointer()
                            and obj.type == "MESH" and obj.mode == "OBJECT"
                            and obj.library is None and obj.data.library is None
                            and len(obj.users_collection) == 1 and obj.data.users == 1
                            and obj.parent is None and not len(obj.modifiers)
                            and not len(obj.constraints) and obj.animation_data is None
                            and obj.data.animation_data is None and obj.data.shape_keys is None
                            and not len(obj.data.materials)
                            and len(obj.data.vertices) == 2 * SEGMENTS
                            and len(obj.data.edges) == 3 * SEGMENTS
                            and len(obj.data.polygons) == SEGMENTS + 2
                            and len(obj.data.loops) == 6 * SEGMENTS
                            and mesh_signature(obj) == self._signature)
        except Exception:
            safe = False
        if not safe:
            self.revoke_local()
            fail("wrong_scene")
        return sid, cid, self._revision, True

    def plan(self, args):
        self._context()
        if self._result is not None:
            fail("single_object_limit")
        return super().plan(args)

    def operation_status(self, operation_id):
        view = super().operation_status(operation_id)
        if self._result is not None and self._result["operation_id"] == operation_id:
            view["result"] = dict(self._result)
            view["result"]["measured_mm"] = list(self._result["measured_mm"])
        if self._failure is not None and self._failure["operation_id"] == operation_id:
            view["failure"] = dict(self._failure)
        return view

    def _budget(self, deadline):
        if self.clock() >= deadline or self.clock() >= self._expires:
            fail("execution_timeout")

    def _validate_new(self, obj, payload, faces):
        self.bpy.context.view_layer.update()
        if (tuple(obj.location) != (0, 0, 0) or tuple(obj.rotation_euler) != (0, 0, 0)
                or tuple(obj.scale) != (1, 1, 1)
                or any(abs(obj.matrix_world[i][j] - (1 if i == j else 0)) > 1e-7
                       for i in range(4) for j in range(4))):
            fail("geometry_invalid")
        mesh = obj.data
        if (len(mesh.edges) != 3 * SEGMENTS or len(mesh.loops) != 6 * SEGMENTS
                or [tuple(p.vertices) for p in mesh.polygons] != faces):
            fail("geometry_invalid")
        return measure_vertices([tuple(obj.matrix_world @ v.co) for v in mesh.vertices], payload)

    def _rollback(self, obj, mesh):
        """Only references allocated by this transaction may be removed."""
        b = self.bpy
        try:
            if obj is not None:
                name, ptr = obj.name, obj.as_pointer()
                b.data.objects.remove(obj, do_unlink=True)
                remaining = b.data.objects.get(name)
                if remaining is not None and remaining.as_pointer() == ptr:
                    return False
            if mesh is not None:
                if mesh.users:
                    return False
                name, ptr = mesh.name, mesh.as_pointer()
                b.data.meshes.remove(mesh)
                remaining = b.data.meshes.get(name)
                if remaining is not None and remaining.as_pointer() == ptr:
                    return False
            return True
        except Exception:
            return False

    def apply(self, operation_id):
        """Offline analogue of blender_apply_operation; no remote registration."""
        ctx = self._context()
        claim = self.gate.claim(ctx, operation_id)
        if not claim["execute"]:
            return self.operation_status(operation_id)
        payload = claim["payload"]
        b = self.bpy
        obj = mesh = None
        deadline = self.clock() + EXECUTION_BUDGET
        try:
            self._budget(deadline)
            name = payload["name"]
            mesh_name = name + "_Mesh"
            if b.data.objects.get(name) is not None or b.data.meshes.get(mesh_name) is not None:
                fail("name_collision")
            vertices, faces = cylinder_geometry(payload)
            mesh = b.data.meshes.new(mesh_name)
            if mesh.name != mesh_name:
                fail("name_collision")
            mesh.from_pydata(vertices, [], faces)
            mesh.update()
            if mesh.validate(verbose=False):
                fail("geometry_invalid")
            self._budget(deadline)
            obj = b.data.objects.new(name, mesh)
            if obj.name != name:
                fail("name_collision")
            obj["bc_object_id"] = str(uuid.uuid4())
            obj["bc_operation_id"] = operation_id
            # Revalidate empty owned context immediately before linking.
            self._context()
            b.context.scene.collection.children[0].objects.link(obj)
            measured = self._validate_new(obj, payload, faces)
            self._budget(deadline)
            self._owned, self._signature = obj, mesh_signature(obj)
            self._revision = 1
            result = {"operation_id": operation_id, "object_id": obj["bc_object_id"],
                      "name": name, "measured_mm": measured, "revision": 1}
            view_result = dict(result, measured_mm=list(measured))
            context = self._context()
            self._budget(deadline)
            settled = self.gate.finish_local(context, operation_id, True)
            self._result = result
        except Exception as exc:
            self._owned = self._signature = None
            self._revision = 0
            code = str(exc) if isinstance(exc, GateError) and str(exc) in {
                "name_collision", "geometry_invalid", "execution_timeout"} else "outcome_unknown"
            rolled_back = self._rollback(obj, mesh)
            if rolled_back:
                try:
                    self.gate.finish_local(self._context(), operation_id, False)
                    self._failure = {"operation_id": operation_id, "error": code,
                                     "rollback_verified": True}
                except Exception:
                    self.revoke_local()
            else:
                self.revoke_local()
            # All failed claimed operations remain terminal/locked; never retry.
            fail(code if rolled_back else "outcome_unknown")
        # The transaction is already settled. Do not perform a new context
        # check that could misreport a just-committed operation as disabled.
        settled["result"] = view_result
        return settled
