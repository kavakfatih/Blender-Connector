"""K06f1 private headless recovery host: compensate only exact claimed writes.

No remote delete, global undo, save/load, file or general execution surface.
The previous K06d/K06e2 hosts keep their original fail-closed semantics.
"""
from copy import deepcopy
import time

import bpy

from . import offline_batch_host as base
from .offline_appearance_batch_host import OfflineAppearanceBatchHost
from .appearance_planner import AppearancePlan, REGISTRY as APPEARANCE
from .modeling_registry import REGISTRY as PRIMITIVES
from .transform_planner import TRANSFORM_REGISTRY
from .recovery_policy import (RECOVERY_POLICY, choose_recovery, RESTORE_UNCHANGED,
                              COMPENSATE_EXACT_TARGET)
from .write_gate import digest, fail

_INVENTORY_KINDS = ("objects", "meshes", "materials", "collections", "scenes",
                    "images", "node_groups", "textures", "curves", "cameras",
                    "lights", "actions", "armatures", "worlds", "libraries", "texts")
_INVENTORY_LIMIT = 256


def _inventory():
    """Bounded process-local ID inventory, not a complete foreign-content audit."""
    result = {}
    for kind in _INVENTORY_KINDS:
        data = getattr(bpy.data, kind)
        if len(data) > _INVENTORY_LIMIT:
            fail("limit_reached")
        result[kind] = {item.as_pointer(): (item.name, item.users) for item in data}
    return result


class OfflineRecoveryBatchHost(OfflineAppearanceBatchHost):
    """Recovery is part of the displayed local preview policy, not a new tool."""
    def __init__(self, batch_id, entries):
        self._approved_inventory = None
        super().__init__(batch_id, entries)

    def _preview_metadata(self):
        return {"failure_policy": RECOVERY_POLICY, "pre_inventory_hash": digest(_inventory()),
                "recovery_scope": "only current claimed owned step"}

    def prepare_local(self, operation_id):
        preview = super().prepare_local(operation_id)
        self._approved_inventory = (operation_id, preview["pre_inventory_hash"])
        return preview

    def _check_inventory_approval(self, operation_id, inventory):
        if self._approved_inventory != (operation_id, digest(inventory)):
            self._ledger.revoke_local()
            fail("wrong_scene")

    def approve_local(self, operation_id, displayed_hash):
        base._main()
        if self._preview is not None and self._preview[0] == operation_id:
            self._check_inventory_approval(operation_id, _inventory())
        return super().approve_local(operation_id, displayed_hash)

    def _expected_inventory(self, prior, operation, row):
        expected = deepcopy(prior)
        additions = []
        if operation in PRIMITIVES:
            op_ptr, mesh_ptr = self._objects[row["id"]]
            additions.extend((("objects",op_ptr,row["name"]),("meshes",mesh_ptr,row["mesh_name"])))
        elif operation == "assign_material":
            additions.append(("materials",self._materials[row["id"]][1],row["material"]["name"]))
        elif operation not in TRANSFORM_REGISTRY and operation not in APPEARANCE:
            fail("unknown_operation")
        for kind, pointer, name in additions:
            if pointer in prior[kind]:
                fail("ownership_violation")
            expected[kind][pointer] = (name, 1)
        return expected

    def _locked(self):
        base._LOCKED = True
        self._ledger.revoke_local()
        fail("outcome_unknown")

    def _claim_open(self, operation_id):
        status = self._ledger.status_local()
        return status["state"] == "open" and any(
            s["operation_id"] == operation_id and s["state"] == "claimed"
            for s in status["steps"])

    def _inverse(self, operation, row, prior_records, prior_revision):
        """Internal inverse only after exact target/context/inventory proof.

        Never accepts object references from the caller, never deletes a
        pre-existing datablock or uses global undo. Only fresh artifacts
        created by the claimed operation are removed.
        """
        collection = self._collection()
        object_id = row["id"]
        obj = collection.objects.get(row["name"])
        if (obj is None or obj.as_pointer() != self._objects[object_id][0]
                or obj.data.as_pointer() != self._objects[object_id][1]
                or obj.users != 1 or obj.data.users != 1
                or tuple(obj.users_collection) != (collection,)):
            fail("ownership_violation")
        if operation in PRIMITIVES:
            if object_id in prior_records or obj.modifiers or obj.data.materials:
                fail("ownership_violation")
            mesh = obj.data
            collection.objects.unlink(obj)
            if obj.users != 0:
                fail("ownership_violation")
            bpy.data.objects.remove(obj, do_unlink=False)
            if mesh.users != 0:
                fail("ownership_violation")
            bpy.data.meshes.remove(mesh, do_unlink=False)
            del self._objects[object_id]
        else:
            prior = prior_records[object_id]
            if operation in TRANSFORM_REGISTRY:
                obj.location = prior["location"]
                obj.rotation_euler = prior["rotation"]
                obj.scale = prior["scale"]
            elif operation == "assign_material":
                if "material" in prior or len(obj.data.materials) != 1:
                    fail("ownership_violation")
                material = obj.data.materials[0]
                if (material is None or material.as_pointer() != self._materials[object_id][1]
                        or material.users != 1 or material.use_fake_user):
                    fail("ownership_violation")
                # Both Blender versions can retain a stale object slot after pop.
                # The prior object was proven to have zero slots, and the only
                # current slot belongs to this claim. Clear the entire one-slot
                # array (not a pre-existing material) and force data refresh.
                obj.data.materials.clear()
                obj.data.update()
                bpy.context.view_layer.update()
                if len(obj.data.materials) or len(obj.material_slots) or material.users != 0:
                    fail("ownership_violation")
                bpy.data.materials.remove(material, do_unlink=False)
                del self._materials[object_id]
            elif operation in ("add_bevel", "add_triangulate"):
                if "modifier" in prior or len(obj.modifiers) != 1:
                    fail("ownership_violation")
                modifier = obj.modifiers[0]
                if modifier.as_pointer() != self._modifiers[object_id][1]:
                    fail("ownership_violation")
                obj.modifiers.remove(modifier)
                del self._modifiers[object_id]
            else:
                fail("unknown_operation")
            obj["bc_revision"] = prior["revision"]
        self._revision = prior_revision
        bpy.context.view_layer.update()

    def _recover(self, operation_id, operation, row, before, target,
                 prior_records, prior_inventory, start):
        try:
            actual, _ = self._read()
            inventory = _inventory()
            before_equal = inventory == prior_inventory
            target_equal = actual == target and inventory == self._expected_inventory(
                prior_inventory, operation, row)
            decision = choose_recovery(
                before, target, actual, claim_open=self._claim_open(operation_id),
                within_deadline=time.monotonic()-start < base._APPLY_LIMIT_SECONDS,
                inventory_before_equal=before_equal, inventory_target_equal=target_equal)
            if decision == COMPENSATE_EXACT_TARGET:
                self._inverse(operation,row,prior_records,before.revision)
            elif decision != RESTORE_UNCHANGED:
                self._locked()
            restored, records = self._read()
            if (restored != before or records != prior_records or _inventory() != prior_inventory
                    or not self._claim_open(operation_id)
                    or time.monotonic()-start >= base._APPLY_LIMIT_SECONDS):
                self._locked()
            if operation in TRANSFORM_REGISTRY:
                old = prior_records[row["id"]]
                obj = self._collection().objects[old["name"]]
                self._verify_base_write(obj, old, None, records)
            status = self._ledger.rollback_local(operation_id,restored)
            # Even a verified compensation stops the remaining batch. Earlier
            # successful operations stay exactly as they were before this step.
            self._preview = None
            self._approved_inventory = None
            return {"execute":True,"state":"rolled_back",
                    "compensated":decision == COMPENSATE_EXACT_TARGET,
                    "restored_revision":restored.revision,"status":status}
        except Exception:
            self._locked()

    def execute_local(self, operation_id):
        before, prior_records = self._check()
        prior_inventory = _inventory()
        if self._preview is not None and self._preview[0] == operation_id:
            _, row, plan, preview_hash, target = self._preview
            self._check_inventory_approval(operation_id,prior_inventory)
            try:
                if plan is None:
                    self._name_free(row)
                elif type(plan) is AppearancePlan:
                    self._material_name_free(row,plan)
            except Exception:
                self._ledger.revoke_local()
                raise
        receipt = self._ledger.claim_local(operation_id,before)
        if not receipt["execute"]:
            return receipt
        start = time.monotonic()
        if self._preview is None or self._preview[0] != operation_id:
            self._locked()
        operation = receipt["payload"]["operation"]
        try:
            if receipt["preview_hash"] != preview_hash:
                fail("commit_mismatch")
            if operation in APPEARANCE:
                if type(plan) is not AppearancePlan:
                    fail("commit_mismatch")
                self._apply_appearance(plan,row)
                obj = None
            else:
                obj = self._apply(operation,row)
            actual, records = self._read()
            if (actual != target or _inventory() != self._expected_inventory(
                    prior_inventory,operation,row)):
                fail("commit_mismatch")
            if operation in APPEARANCE:
                if records[row["id"]] != row or row["id"] not in self._evaluated:
                    fail("commit_mismatch")
                result = {"evaluated_local_metrics":deepcopy(self._evaluated[row["id"]])}
            else:
                measured = self._verify_base_write(obj,row,plan,records)
                result = {"measured_world_dimensions_mm":measured}
            if time.monotonic()-start >= base._APPLY_LIMIT_SECONDS:
                fail("execution_timeout")
        except Exception:
            return self._recover(operation_id,operation,row,before,target,
                                 prior_records,prior_inventory,start)
        # Never compensate after a settlement attempt: a committed step might
        # have succeeded even if its receipt is lost. Reconcile via ledger.
        try:
            status = self._ledger.settle_local(operation_id,actual)
        except Exception:
            self._locked()
        self._preview = None
        self._approved_inventory = None
        return {"execute":True,"state":"applied","status":status,**result}
