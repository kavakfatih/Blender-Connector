"""K06d isolated, offline Blender host candidate.

Only a dedicated unsaved headless scene. No add-on registration, transport,
MCP tools, operators, file operations, remote approval, or production mode.
The synthetic test runner owns cleanup. A failed/ambiguous apply locks this
module for the remainder of the process; no automatic compensation.
"""
from copy import deepcopy
import math
import struct
import threading
import time
import uuid

import bpy

from .batch_ledger import BatchLedger, Context, MAX_OBJECTS, MAX_VERTICES, MAX_FACES
from .modeling_registry import REGISTRY
from .primitive_geometry import generate_mesh
from .transform_planner import (OwnedObjectSnapshot, plan_transform,
                                verify_applied_snapshot, rotation_matrix_xyz,
                                LOCATION_TOL_MM)
from .write_gate import digest, fail, uuid4_text

_LOCKED = False
_ACTIVE = None
_APPLY_LIMIT_SECONDS = 5.0


def _main():
    if threading.current_thread() is not threading.main_thread():
        fail("wrong_thread")


def _f32(value):
    result = struct.unpack("f", struct.pack("f", value))[0]
    if not math.isfinite(result):
        fail("invalid_input")
    return 0.0 if result == 0.0 else result


def _vec(values):
    return tuple(_f32(float(v)) for v in values)


def _edges(faces):
    return tuple(sorted({tuple(sorted((a, b))) for face in faces
                         for a, b in zip(face, face[1:] + face[:1])}))


def _extents(coords):
    return tuple((max(v[i] for v in coords) - min(v[i] for v in coords)) * 1000
                 for i in range(3))


def _world_extents(record):
    matrix = rotation_matrix_xyz(tuple(math.degrees(x) for x in record["rotation"]))
    vertices = [tuple(sum(matrix[i][j] * co[j] * record["scale"][j]
                          for j in range(3)) for i in range(3))
                for co in record["vertices"]]
    return _extents(vertices)


def _context(scene_id, collection_id, revision, records):
    rows = [records[key] for key in sorted(records)]
    return Context(scene_id, collection_id, revision,
                   digest({"revision": revision, "objects": rows}),
                   len(rows), sum(len(row["vertices"]) for row in rows),
                   sum(len(row["faces"]) for row in rows), True)


def _snapshot(record, collection_id):
    # The live record reader has already verified these eligibility conditions.
    return OwnedObjectSnapshot(
        object_id=record["id"], collection_id=collection_id,
        revision=record["revision"],
        mesh_signature=digest({key: record[key] for key in ("vertices", "edges", "faces")}),
        local_dimensions_mm=tuple(round(x, 4) for x in _extents(record["vertices"])),
        location_mm=tuple(x * 1000 for x in record["location"]),
        rotation_deg=tuple(math.degrees(x) for x in record["rotation"]),
        scale=record["scale"],
        object_tag_valid=True, collection_tag_valid=True, revision_tag_valid=True,
        collection_count=1, collection_users=1, object_users=1, mesh_users=1,
        is_scene_object=True, is_mesh=True, is_library_linked=False, has_parent=False,
        modifier_count=0, constraint_count=0, has_animation=False, has_shape_keys=False,
        material_count=0, in_object_mode=True, origin_centered=True)


class OfflineBatchHost:
    """Private host for one batch; construction itself creates an empty collection.

    Creation object UUID = creation operation UUID (stable only within this batch).
    Initial object revision = 1, independent of collection revision.
    """
    def __init__(self, batch_id, entries):
        global _ACTIVE
        _main()
        if _LOCKED:
            fail("outcome_unknown")
        if _ACTIVE is not None and _ACTIVE.status_local()["state"] == "open":
            fail("busy")
        if (not bpy.app.background or bpy.data.filepath or len(bpy.data.scenes) != 1
                or bpy.context.mode != "OBJECT"
                or bpy.context.scene.unit_settings.scale_length != 1.0):
            fail("wrong_scene")
        self._scene = bpy.context.scene
        self._scene_ptr = self._scene.as_pointer()
        self._scene_id, self._collection_id = str(uuid.uuid4()), str(uuid.uuid4())
        self._revision = 0
        self._objects = {}
        self._preview = None
        # Validate all schemas and aggregate budgets prior to creating a collection.
        initial = _context(self._scene_id, self._collection_id, 0, {})
        self._ledger = self._new_ledger(batch_id, entries, initial)
        self._entries = deepcopy(entries)
        self._collection_name = "BC_K06D_" + self._collection_id
        collection = bpy.data.collections.new(self._collection_name)
        self._collection_ptr = collection.as_pointer()
        collection["bc_collection_id"] = self._collection_id
        collection["bc_collection_role"] = "owned"
        self._scene.collection.children.link(collection)
        self._read()
        _ACTIVE = self

    def _new_ledger(self, batch_id, entries, initial):
        return BatchLedger(batch_id, entries, initial)

    def _decoration(self, obj, row):
        if len(obj.modifiers) or len(obj.data.materials):
            fail("ownership_violation")
        return {}

    def _preview_metadata(self):
        # Optional trusted local host policy included in the approval hash.
        return {}

    def _validate_proposed(self, records):
        # Extended local host may enforce additional evaluated-mesh budgets.
        pass

    def _collection(self):
        _main()
        collection = bpy.data.collections.get(self._collection_name)
        if (not bpy.app.background or bpy.data.filepath or len(bpy.data.scenes) != 1
                or bpy.context.scene.as_pointer() != self._scene_ptr
                or bpy.context.mode != "OBJECT"
                or bpy.context.scene.unit_settings.scale_length != 1.0
                or collection is None or collection.as_pointer() != self._collection_ptr
                or collection.library is not None or collection.override_library is not None
                or collection.users != 1 or len(collection.children)
                or self._scene.collection.children.get(collection.name) != collection
                or collection.get("bc_collection_id") != self._collection_id
                or collection.get("bc_collection_role") != "owned"):
            fail("ownership_violation")
        return collection

    def _record(self, obj, collection):
        object_id = obj.get("bc_object_id")
        rev = obj.get("bc_revision")
        if (not uuid4_text(object_id) or type(rev) is not int or rev < 1
                or obj.get("bc_collection_id") != self._collection_id
                or self._objects.get(object_id, (None, None))[0] != obj.as_pointer()
                or obj.type != "MESH" or obj.mode != "OBJECT"
                or obj.library is not None or obj.override_library is not None
                or obj.users != 1 or tuple(obj.users_collection) != (collection,)
                or self._scene.objects.get(obj.name) != obj
                or obj.parent is not None or obj.children
                or obj.constraints or obj.animation_data is not None
                or obj.rotation_mode != "XYZ" or obj.instance_type != "NONE"
                or tuple(obj.delta_location) != (0., 0., 0.)
                or tuple(obj.delta_rotation_euler) != (0., 0., 0.)
                or tuple(obj.delta_rotation_quaternion) != (1., 0., 0., 0.)
                or tuple(obj.delta_scale) != (1., 1., 1.)):
            fail("ownership_violation")
        mesh = obj.data
        if (self._objects[object_id][1] != mesh.as_pointer()
                or mesh.library is not None or mesh.override_library is not None
                or mesh.users != 1 or mesh.animation_data is not None
                or mesh.shape_keys is not None
                or len(mesh.vertices) > MAX_VERTICES or len(mesh.polygons) > MAX_FACES
                or len(mesh.edges) > MAX_VERTICES * 3
                or len(mesh.loops) > MAX_FACES * 64):
            fail("ownership_violation")
        vertices = tuple(_vec(v.co) for v in mesh.vertices)
        faces = tuple(tuple(p.vertices) for p in mesh.polygons)
        edges = tuple(sorted(tuple(sorted(e.vertices)) for e in mesh.edges))
        if not vertices or not faces or edges != _edges(faces):
            fail("ownership_violation")
        if any(abs(max(v[i] for v in vertices) + min(v[i] for v in vertices)) > 2e-6
               for i in range(3)):
            fail("ownership_violation")
        row = {"id": object_id, "revision": rev, "name": obj.name,
                "mesh_name": mesh.name, "vertices": vertices, "faces": faces,
                "edges": edges, "location": _vec(obj.location),
                "rotation": _vec(obj.rotation_euler), "scale": _vec(obj.scale)}
        row.update(self._decoration(obj, row))
        return row

    def _read(self):
        collection = self._collection()
        if len(collection.objects) > MAX_OBJECTS:
            fail("limit_reached")
        records = {}
        for obj in collection.objects:
            row = self._record(obj, collection)
            if row["id"] in records:
                fail("ownership_violation")
            records[row["id"]] = row
        if set(records) != set(self._objects):
            fail("ownership_violation")
        ctx = _context(self._scene_id, self._collection_id, self._revision, records)
        if ctx.vertex_count > MAX_VERTICES or ctx.face_count > MAX_FACES:
            fail("limit_reached")
        return ctx, records

    def _check(self):
        _main()
        if _LOCKED:
            self._ledger.revoke_local()
            fail("outcome_unknown")
        try:
            return self._read()
        except Exception:
            self._ledger.revoke_local()
            raise

    def _entry(self, operation_id):
        for entry in self._entries:
            if entry["operation_id"] == operation_id:
                return entry
        fail("unknown_operation")

    def _name_free(self, row):
        if (bpy.data.objects.get(row["name"]) is not None
                or bpy.data.meshes.get(row["mesh_name"]) is not None
                or any(obj.get("bc_object_id") == row["id"] for obj in bpy.data.objects)):
            fail("name_collision")

    def prepare_local(self, operation_id):
        """Build preview only from local evidence; no geometry is changed."""
        before, records = self._check()
        entry = self._entry(operation_id)
        operation, args = entry["operation"], entry["args"]
        plan = None
        proposed = dict(records)
        if operation in REGISTRY:
            data = generate_mesh(operation, args)
            faces = data.faces
            row = {"id": operation_id, "revision": 1, "name": args["name"],
                   "mesh_name": args["name"] + "_mesh",
                   "vertices": tuple(_vec(v) for v in data.vertices), "faces": faces,
                   "edges": _edges(faces), "location": (0., 0., 0.),
                   "rotation": (0., 0., 0.), "scale": (1., 1., 1.)}
            self._name_free(row)
        else:
            if args["object_id"] not in records:
                fail("wrong_object")
            row = dict(records[args["object_id"]])
            plan = plan_transform(operation, args, _snapshot(row, self._collection_id))
            row.update(revision=plan.next_revision,
                       location=_vec(x / 1000 for x in plan.target_location_mm),
                       rotation=_vec(math.radians(x) for x in plan.target_rotation_deg),
                       scale=_vec(plan.target_scale))
            # Reject preview if Blender's storage precision violates the planner.
            verify_applied_snapshot(plan, _snapshot(row, self._collection_id))
        proposed[row["id"]] = row
        self._validate_proposed(proposed)
        target = _context(self._scene_id, self._collection_id, self._revision + 1, proposed)
        preview = {"operation_id": operation_id, "operation": operation,
                   "object_id": row["id"], "name": row["name"],
                   "object_revision": row["revision"], "collection_revision": target.revision,
                   "vertices": len(row["vertices"]), "faces": len(row["faces"]),
                   "location_mm": tuple(x * 1000 for x in row["location"]),
                   "rotation_deg": tuple(math.degrees(x) for x in row["rotation"]),
                   "scale": row["scale"], "world_dimensions_mm": _world_extents(row),
                   "target_state_hash": target.state_hash,
                   "planner_hash": plan.plan_hash if plan else None}
        preview.update(self._preview_metadata())
        preview_hash = digest(preview)
        approval_hash = self._ledger.prepare_local(operation_id, before, target, preview_hash)
        self._preview = (operation_id, row, plan, preview_hash, target)
        return {**preview, "preview_hash": preview_hash, "approval_hash": approval_hash}

    def approve_local(self, operation_id, displayed_hash):
        before, _ = self._check()
        self._ledger.approve_local(operation_id, displayed_hash, before)

    def _apply(self, operation, row):
        collection = self._collection()
        if operation in REGISTRY:
            mesh = bpy.data.meshes.new(row["mesh_name"])
            mesh.from_pydata(row["vertices"], [], row["faces"])
            mesh.update(calc_edges=True)
            if mesh.validate(verbose=False):
                fail("geometry_invalid")
            obj = bpy.data.objects.new(row["name"], mesh)
            obj["bc_object_id"] = row["id"]
            obj["bc_collection_id"] = self._collection_id
            collection.objects.link(obj)
            self._objects[row["id"]] = (obj.as_pointer(), mesh.as_pointer())
            obj.rotation_mode = "XYZ"
        else:
            obj = collection.objects.get(row["name"])
            if obj is None or obj.as_pointer() != self._objects[row["id"]][0]:
                fail("ownership_violation")
        obj.location = row["location"]
        obj.rotation_euler = row["rotation"]
        obj.scale = row["scale"]
        obj["bc_revision"] = row["revision"]
        self._revision += 1
        bpy.context.view_layer.update()
        return obj

    def _verify_base_write(self, obj, row, plan, records):
        applied = records[row["id"]]
        if plan is not None:
            verify_applied_snapshot(plan, _snapshot(applied, self._collection_id))
        points = [tuple(obj.matrix_world @ v.co) for v in obj.data.vertices]
        matrix = rotation_matrix_xyz(tuple(math.degrees(x) for x in row["rotation"]))
        for point, co in zip(points, row["vertices"]):
            expected = tuple(row["location"][i] + sum(
                matrix[i][j] * co[j] * row["scale"][j] for j in range(3))
                for i in range(3))
            if any(abs(a - b) * 1000 > LOCATION_TOL_MM
                   for a, b in zip(point, expected)):
                fail("commit_mismatch")
        measured = _extents(points)
        predicted = _world_extents(row)
        if any(abs(a - b) > LOCATION_TOL_MM for a, b in zip(measured, predicted)):
            fail("commit_mismatch")
        return measured

    def execute_local(self, operation_id):
        global _LOCKED
        before, _ = self._check()
        if self._preview is not None and self._preview[0] == operation_id:
            _, row, plan, preview_hash, target = self._preview
            if plan is None:
                try:
                    self._name_free(row)
                except Exception:
                    self._ledger.revoke_local()
                    raise
        receipt = self._ledger.claim_local(operation_id, before)
        if not receipt["execute"]:
            return receipt
        # Any exception after claim is ambiguous, even if the first write failed.
        start = time.monotonic()
        try:
            if self._preview is None or self._preview[0] != operation_id:
                fail("commit_mismatch")
            if receipt["preview_hash"] != preview_hash:
                fail("commit_mismatch")
            obj = self._apply(receipt["payload"]["operation"], row)
            actual, records = self._read()
            if actual != target:
                fail("commit_mismatch")
            measured = self._verify_base_write(obj, row, plan, records)
            if time.monotonic() - start >= _APPLY_LIMIT_SECONDS:
                fail("execution_timeout")
            status = self._ledger.settle_local(operation_id, actual)
            self._preview = None
            return {"execute": True, "state": "applied", "status": status,
                    "measured_world_dimensions_mm": measured}
        except Exception:
            _LOCKED = True
            self._ledger.revoke_local()
            fail("outcome_unknown")

    def status_local(self):
        return self._ledger.status_local()

    def revoke_local(self):
        return self._ledger.revoke_local()
