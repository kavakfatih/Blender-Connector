"""K06e2 private, opt-in headless mixed batch host (no MCP or UI registration).

The default K06d host remains pristine-only. This separate host enables the
three K06e1 operations, one generated material and one non-destructive
modifier per owned primitive. All claims and settlements use BatchLedger.
Only base geometry is included in its count fields; evaluated reservations
and actual evaluated mesh verification are separate, mandatory checks.
"""
from copy import deepcopy
import json
import math
import time

import bpy

from . import offline_batch_host as base
from .appearance_planner import (REGISTRY, AppearancePlan, plan_appearance,
                                 primitive_evidence, verify_evaluated, MAX_EVAL_LOOPS)
from .batch_ledger import BatchLedger
from .modeling_registry import REGISTRY as PRIMITIVES
from .transform_planner import TRANSFORM_REGISTRY
from .write_gate import fail, digest

MAX_TOTAL_EVAL_VERTICES = 2048
MAX_TOTAL_EVAL_FACES = 4096
MAX_TOTAL_EVAL_LOOPS = 32768


def _expected(plan):
    params = json.loads(plan.parameters_json)
    if plan.operation == "assign_material":
        return {"name": params["material_name"], "base_color": base._vec(params["base_color"]),
                "metallic": base._f32(params["metallic"]), "roughness": base._f32(params["roughness"]),
                "plan_hash": plan.plan_hash}
    result = dict(params)
    for key in ("width_m", "profile", "angle_limit"):
        if key in result:
            result[key] = base._f32(result[key])
    result["name"] = "BC_K06E_" + json.loads(plan.payload_json)["request_id"]
    result["plan_hash"] = plan.plan_hash
    return result


def _simple(value):
    """Read only scalar/array defaults of the trusted fixed node graph."""
    if type(value) in (bool, int, str) or value is None:
        return value
    if type(value) is float:
        if not math.isfinite(value):
            fail("ownership_violation")
        return value or 0.
    try:
        values = tuple(value)
    except TypeError:
        fail("ownership_violation")
    if len(values) > 32 or any(type(v) not in (int, float, bool) or not math.isfinite(v)
                               for v in values):
        fail("ownership_violation")
    return values


def _graph(material):
    tree = material.node_tree
    if (tree is None or not material.use_nodes or tree.animation_data is not None
            or len(tree.nodes) != 2 or len(tree.links) != 1
            or sorted(node.type for node in tree.nodes) != ["BSDF_PRINCIPLED", "OUTPUT_MATERIAL"]):
        fail("ownership_violation")
    bsdf = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
    output = next(node for node in tree.nodes if node.type == "OUTPUT_MATERIAL")
    link = tree.links[0]
    if (link.from_node != bsdf or link.to_node != output
            or link.from_socket.name != "BSDF" or link.to_socket.name != "Surface"
            or not output.is_active_output or bsdf.mute or output.mute):
        fail("ownership_violation")
    # Capture all fixed input defaults, not merely the five approved values.
    signature = digest([(s.identifier, s.type, s.is_linked,
                         _simple(s.default_value) if hasattr(s, "default_value") else None)
                        for node in (bsdf, output) for s in node.inputs])
    return bsdf, signature


def _extra_modifier_state(modifier):
    # Additional settings of these two fixed Blender modifier types which can
    # affect geometry or appearance. No arbitrary caller-controlled RNA access.
    fields = ("show_viewport", "show_render", "show_in_editmode", "show_on_cage",
              "profile_type", "miter_outer", "miter_inner", "spread", "loop_slide",
              "harden_normals", "material", "mark_seam", "mark_sharp",
              "face_strength_mode", "vmesh_method", "vertex_group",
              "invert_vertex_group", "keep_custom_normals")
    return digest({key: _simple(getattr(modifier, key)) for key in fields
                   if hasattr(modifier, key)})


class OfflineAppearanceBatchHost(base.OfflineBatchHost):
    """Dedicated factory-startup host; no new live operations exposed."""
    def __init__(self, batch_id, entries):
        self._materials = {}
        self._modifiers = {}
        self._evaluated = {}
        super().__init__(batch_id, entries)

    def _new_ledger(self, batch_id, entries, initial):
        return BatchLedger(batch_id, entries, initial, allow_appearance=True)

    def _creation(self, row):
        creation = self._entry(row["id"])
        if creation["operation"] not in PRIMITIVES:
            fail("ownership_violation")
        vertices, faces, signature = primitive_evidence(creation["operation"], creation["args"])
        if (vertices != row["vertices"] or faces != row["faces"]
                or signature != base._snapshot(row, self._collection_id).mesh_signature):
            fail("geometry_mismatch")
        return creation

    def _read_material(self, obj, owned):
        plan, pointer, graph_signature = owned
        if len(obj.data.materials) != 1 or len(obj.material_slots) != 1:
            fail("ownership_violation")
        mat = obj.data.materials[0]
        if (mat is None or mat.as_pointer() != pointer or mat.users != 1
                or mat.library is not None or mat.override_library is not None
                or mat.animation_data is not None
                or obj.material_slots[0].link != "DATA" or obj.material_slots[0].material != mat
                or any(poly.material_index != 0 for poly in obj.data.polygons)):
            fail("ownership_violation")
        bsdf, actual_signature = _graph(mat)
        if actual_signature != graph_signature:
            fail("ownership_violation")
        actual = {"name": mat.name, "base_color": base._vec(bsdf.inputs["Base Color"].default_value),
                  "metallic": base._f32(bsdf.inputs["Metallic"].default_value),
                  "roughness": base._f32(bsdf.inputs["Roughness"].default_value),
                  "plan_hash": plan.plan_hash}
        if actual != _expected(plan) or base._vec(mat.diffuse_color) != actual["base_color"]:
            fail("commit_mismatch")
        return actual

    def _read_modifier(self, obj, owned):
        plan, pointer, extra_signature = owned
        if len(obj.modifiers) != 1:
            fail("ownership_violation")
        mod = obj.modifiers[0]
        expected = _expected(plan)
        if (mod.as_pointer() != pointer or mod.type != expected["type"]
                or not mod.show_viewport or not mod.show_render
                or _extra_modifier_state(mod) != extra_signature):
            fail("ownership_violation")
        actual = {"name": mod.name, "type": mod.type, "plan_hash": plan.plan_hash}
        if mod.type == "BEVEL":
            actual.update(width_m=base._f32(mod.width), segments=mod.segments,
                          profile=base._f32(mod.profile), affect=mod.affect,
                          offset_type=mod.offset_type, limit_method=mod.limit_method,
                          angle_limit=base._f32(mod.angle_limit),
                          use_clamp_overlap=mod.use_clamp_overlap)
        elif mod.type == "TRIANGULATE":
            actual.update(quad_method=mod.quad_method, ngon_method=mod.ngon_method,
                          min_vertices=mod.min_vertices)
        else:
            fail("ownership_violation")
        if actual != expected:
            fail("commit_mismatch")
        return actual

    def _decoration(self, obj, row):
        object_id = row["id"]
        data = {}
        if object_id in self._materials:
            data["material"] = self._read_material(obj, self._materials[object_id])
        elif len(obj.data.materials) or len(obj.material_slots):
            fail("ownership_violation")
        if object_id in self._modifiers:
            data["modifier"] = self._read_modifier(obj, self._modifiers[object_id])
        elif len(obj.modifiers):
            fail("ownership_violation")
        if data:
            self._creation(row)
        return data

    def _reservation(self, row):
        v, f = len(row["vertices"]), len(row["faces"])
        modifier = row.get("modifier")
        if modifier is None:
            return v, f, sum(map(len, row["faces"]))
        if modifier["type"] == "BEVEL":
            return 512, 512, MAX_EVAL_LOOPS
        if modifier["type"] == "TRIANGULATE":
            tris = sum(len(face)-2 for face in row["faces"])
            return v, tris, 3*tris
        fail("ownership_violation")

    def _validate_proposed(self, records):
        totals = tuple(sum(row[i] for row in map(self._reservation, records.values()))
                       for i in range(3))
        if any(x > limit for x, limit in zip(totals, (MAX_TOTAL_EVAL_VERTICES,
                                                      MAX_TOTAL_EVAL_FACES,
                                                      MAX_TOTAL_EVAL_LOOPS))):
            fail("limit_reached")
        return totals

    def _read(self):
        ctx, records = super()._read()
        self._validate_proposed(records)
        evaluated = {}
        if self._materials or self._modifiers:
            bpy.context.view_layer.update()
            depsgraph = bpy.context.evaluated_depsgraph_get()
            for object_id, row in records.items():
                owned = self._modifiers.get(object_id) or self._materials.get(object_id)
                if owned is None:
                    continue
                plan = owned[0]
                creation = self._creation(row)
                obj = self._collection().objects.get(row["name"])
                result = obj.evaluated_get(depsgraph)
                mesh = result.to_mesh()
                try:
                    reserved = self._reservation(row)
                    counts = (len(mesh.vertices), len(mesh.polygons), len(mesh.loops))
                    if any(a > b for a,b in zip(counts, reserved)):
                        fail("limit_reached")
                    if "material" in row and (len(mesh.materials) != 1
                            or mesh.materials[0] is None
                            or getattr(mesh.materials[0], "original", mesh.materials[0]) != obj.data.materials[0]
                            or any(p.material_index != 0 for p in mesh.polygons)):
                        fail("commit_mismatch")
                    verts = tuple(base._vec(v.co) for v in mesh.vertices)
                    faces = tuple(tuple(p.vertices) for p in mesh.polygons)
                    evaluated[object_id] = verify_evaluated(
                        plan, creation["operation"], creation["args"], verts, faces)
                finally:
                    result.to_mesh_clear()
        self._evaluated = evaluated
        return ctx, records

    def _material_name_free(self, row, plan):
        if plan.operation == "assign_material" and bpy.data.materials.get(row["material"]["name"]) is not None:
            fail("name_collision")

    def prepare_local(self, operation_id):
        base._main()
        entry = self._entry(operation_id)
        operation, args = entry["operation"], entry["args"]
        if operation not in REGISTRY:
            if operation in TRANSFORM_REGISTRY:
                _, records = self._check()
                row = records.get(args["object_id"])
                if row and ("material" in row or "modifier" in row):
                    fail("unsupported_geometry")
            return super().prepare_local(operation_id)
        before, records = self._check()
        row = records.get(args["object_id"])
        if row is None:
            fail("wrong_object")
        row = dict(row)
        slot = "material" if operation == "assign_material" else "modifier"
        if slot in row:
            fail("ownership_violation")
        creation = self._creation(row)
        # The pristine base snapshot is independently proven by _creation and
        # all existing decorations were verified by _read. The outer batch hash
        # also binds the existing appearance state (including the other slot).
        plan = plan_appearance(operation, args, base._snapshot(row, self._collection_id),
                               creation["operation"], creation["args"])
        row[slot] = _expected(plan)
        row["revision"] = plan.next_revision
        self._material_name_free(row, plan)
        proposed = dict(records)
        proposed[row["id"]] = row
        totals = self._validate_proposed(proposed)
        target = base._context(self._scene_id, self._collection_id, self._revision+1, proposed)
        preview = {"operation_id": operation_id, "operation": operation,
                   "object_id": row["id"], "name": row["name"],
                   "object_revision": row["revision"], "collection_revision": target.revision,
                   "base_world_dimensions_mm": base._world_extents(row),
                   "expected_evaluated_local_dimensions_mm": base._extents(row["vertices"]),
                   "material": row.get("material"), "modifier": row.get("modifier"),
                   "evaluated_reservation": self._reservation(row),
                   "aggregate_evaluated_reservation": totals,
                   "target_state_hash": target.state_hash, "planner_hash": plan.plan_hash}
        preview.update(self._preview_metadata())
        preview_hash = digest(preview)
        approval_hash = self._ledger.prepare_local(operation_id, before, target, preview_hash)
        self._preview = (operation_id, row, plan, preview_hash, target)
        # Return detached nested values; caller mutation must not change the plan.
        return deepcopy({**preview, "preview_hash": preview_hash, "approval_hash": approval_hash})

    def _apply_appearance(self, plan, row):
        obj = self._collection().objects.get(row["name"])
        if obj is None or obj.as_pointer() != self._objects[row["id"]][0]:
            fail("ownership_violation")
        if plan.operation == "assign_material":
            p = row["material"]
            mat = bpy.data.materials.new(p["name"])
            mat.use_nodes = True
            bsdf, _ = _graph(mat)
            bsdf.inputs["Base Color"].default_value = p["base_color"]
            bsdf.inputs["Metallic"].default_value = p["metallic"]
            bsdf.inputs["Roughness"].default_value = p["roughness"]
            mat.diffuse_color = p["base_color"]
            obj.data.materials.append(mat)
            _, signature = _graph(mat)
            self._materials[row["id"]] = (plan, mat.as_pointer(), signature)
        else:
            p = row["modifier"]
            mod = obj.modifiers.new(p["name"], p["type"])
            if plan.operation == "add_bevel":
                mod.affect = "EDGES"
                mod.offset_type = "OFFSET"
                mod.width = p["width_m"]
                mod.segments = p["segments"]
                mod.profile = p["profile"]
                mod.limit_method = "ANGLE"
                mod.angle_limit = p["angle_limit"]
                mod.use_clamp_overlap = True
            elif plan.operation == "add_triangulate":
                mod.quad_method = "FIXED"
                mod.ngon_method = "CLIP"
                mod.min_vertices = 4
            else:
                fail("unknown_operation")
            self._modifiers[row["id"]] = (plan, mod.as_pointer(), _extra_modifier_state(mod))
        obj["bc_revision"] = row["revision"]
        self._revision += 1
        bpy.context.view_layer.update()

    def execute_local(self, operation_id):
        base._main()
        if self._entry(operation_id)["operation"] not in REGISTRY:
            return super().execute_local(operation_id)
        before, _ = self._check()
        if self._preview is not None and self._preview[0] == operation_id:
            _, row, plan, preview_hash, target = self._preview
            try:
                self._material_name_free(row, plan)
            except Exception:
                self._ledger.revoke_local()
                raise
        receipt = self._ledger.claim_local(operation_id, before)
        if not receipt["execute"]:
            return receipt
        start = time.monotonic()
        try:
            if (self._preview is None or self._preview[0] != operation_id
                    or type(plan) is not AppearancePlan or receipt["preview_hash"] != preview_hash):
                fail("commit_mismatch")
            self._apply_appearance(plan, row)
            actual, records = self._read()
            if actual != target or records[row["id"]] != row or row["id"] not in self._evaluated:
                fail("commit_mismatch")
            if time.monotonic()-start >= base._APPLY_LIMIT_SECONDS:
                fail("execution_timeout")
            status = self._ledger.settle_local(operation_id, actual)
            self._preview = None
            return {"execute":True,"state":"applied","status":status,
                    "evaluated_local_metrics":deepcopy(self._evaluated[row["id"]])}
        except Exception:
            base._LOCKED = True
            self._ledger.revoke_local()
            fail("outcome_unknown")
