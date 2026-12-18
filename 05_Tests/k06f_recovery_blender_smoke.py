"""K06f1 real Blender recovery and local receipt-loss simulation.

Run in two fresh headless processes: default (verified compensation + unknown
inventory drift) and -- inverse_failure (interrupted internal compensation).
Fixture-only fault injection; no network, file, save, undo or external scene.
"""
import importlib
import json
from pathlib import Path
import sys
import types
import uuid

import bpy

assert bpy.app.background and not bpy.data.filepath
root=Path(__file__).resolve().parents[1]/"04_Blender_Addon"/"blender_connector"
pkg=types.ModuleType("bc_k06f_embedded")
pkg.__path__=[str(root)]
sys.modules[pkg.__name__]=pkg
recovery=importlib.import_module(pkg.__name__+".offline_recovery_batch_host")
base=importlib.import_module(pkg.__name__+".offline_batch_host")
gate=importlib.import_module(pkg.__name__+".write_gate")
scene=bpy.context.scene
mode=sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "normal"
assert mode in ("normal","inverse_failure")


def uid():
    return str(uuid.uuid4())


def new(operation,**args):
    op_id=uid()
    if not operation.startswith("create_"):
        args["request_id"]=op_id
    return {"operation_id":op_id,"operation":operation,"args":args}


def box(name):
    return new("create_box",name=name,width_mm=20,depth_mm=30,height_mm=40)


def material(item,revision=1):
    return new("assign_material",object_id=item["operation_id"],expected_revision=revision,
               red=.22,green=.36,blue=.65,metallic=.85,roughness=.32)


def bevel(item,revision=1):
    return new("add_bevel",object_id=item["operation_id"],expected_revision=revision,
               width_mm=1.5,segments=2)


def expect(code,fn):
    try:
        fn()
    except gate.GateError as exc:
        assert str(exc)==code,(code,str(exc))
    else:
        raise AssertionError("Expected "+code)


def baseline_fingerprint():
    return {obj.as_pointer():(obj.name,tuple(obj.location),tuple(obj.rotation_euler),
                              tuple(obj.scale),tuple(c.as_pointer() for c in obj.users_collection),
                              obj.data.as_pointer() if obj.data else None)
            for obj in scene.objects}


baseline=baseline_fingerprint()
original_inventory=recovery._inventory()


def check_baseline():
    actual=baseline_fingerprint()
    assert all(actual[k]==v for k,v in baseline.items())
    assert not bpy.data.filepath


def prepare(host,step):
    op=step["operation_id"]
    preview=host.prepare_local(op)
    assert preview["failure_policy"]==recovery.RECOVERY_POLICY
    assert preview["recovery_scope"]=="only current claimed owned step"
    assert len(preview["pre_inventory_hash"])==64
    host.approve_local(op,preview["approval_hash"])
    return preview


def apply(host,step):
    prepare(host,step)
    result=host.execute_local(step["operation_id"])
    assert result["state"]=="applied"
    check_baseline()
    return result


def fail_after(host,method):
    original=getattr(host,method)
    def fixture(*args):
        original(*args)
        raise RuntimeError("synthetic post-write failure")
    setattr(host,method,fixture)


def check_rollback(host,step,prior,inventory,compensated):
    result=host.execute_local(step["operation_id"])
    assert result["state"]=="rolled_back" and result["compensated"]==compensated
    assert host._read()==prior
    assert recovery._inventory()==inventory
    assert result["restored_revision"]==prior[0].revision
    assert host.status_local()["state"] in ("stopped","partial")
    replay=host.execute_local(step["operation_id"])
    assert not replay["execute"] and replay["state"]=="rolled_back"
    check_baseline()
    return {"operation":step["operation"],"compensated":compensated,
            "restored_revision":result["restored_revision"],
            "batch_state":result["status"]["state"]}


try:
    if mode=="normal":
        results=[]

        # A failure before any write may only be recorded if exact pre-state
        # AND bounded datablock inventory are unchanged.
        item=box("K06F_NoWrite")
        later=box("K06F_NoWriteLater")
        h=recovery.OfflineRecoveryBatchHost(uid(),[item,later])
        prepare(h,item)
        prior, inventory=h._read(),recovery._inventory()
        def before_write(*args):
            raise RuntimeError("synthetic no-write exception")
        h._apply=before_write
        results.append(check_rollback(h,item,prior,inventory,False))
        assert h.status_local()["steps"][1]["state"]=="skipped"
        expect("batch_closed",lambda:h.execute_local(later["operation_id"]))

        # Exact created object and its exclusively owned mesh are compensated.
        item=box("K06F_CreateRollback")
        h=recovery.OfflineRecoveryBatchHost(uid(),[item])
        prepare(h,item)
        prior,inventory=h._read(),recovery._inventory()
        fail_after(h,"_apply")
        results.append(check_rollback(h,item,prior,inventory,True))
        assert bpy.data.objects.get("K06F_CreateRollback") is None
        assert bpy.data.meshes.get("K06F_CreateRollback_mesh") is None

        # Restore only the current transform and preserve the earlier commit.
        item=box("K06F_Transform")
        move=new("set_translation",object_id=item["operation_id"],expected_revision=1,
                 x_mm=120,y_mm=-30,z_mm=25)
        h=recovery.OfflineRecoveryBatchHost(uid(),[item,move])
        apply(h,item)
        prepare(h,move)
        prior,inventory=h._read(),recovery._inventory()
        fail_after(h,"_apply")
        results.append(check_rollback(h,move,prior,inventory,True))
        obj=h._collection().objects["K06F_Transform"]
        assert tuple(obj.location)==(0.,0.,0.) and obj["bc_revision"]==1
        assert h.status_local()["steps"][0]["state"]=="applied"

        # A material survives compensation of a subsequent modifier.
        item=box("K06F_MaterialKept")
        m=material(item)
        b=bevel(item,2)
        h=recovery.OfflineRecoveryBatchHost(uid(),[item,m,b])
        apply(h,item)
        apply(h,m)
        mat=h._collection().objects["K06F_MaterialKept"].data.materials[0]
        pointer=mat.as_pointer()
        prepare(h,b)
        prior,inventory=h._read(),recovery._inventory()
        fail_after(h,"_apply_appearance")
        results.append(check_rollback(h,b,prior,inventory,True))
        obj=h._collection().objects["K06F_MaterialKept"]
        assert len(obj.modifiers)==0 and obj.data.materials[0].as_pointer()==pointer
        assert obj["bc_revision"]==2

        # A modifier survives compensation of a subsequent generated material.
        item=new("create_cylinder",name="K06F_ModifierKept",diameter_mm=100,height_mm=20)
        tri=new("add_triangulate",object_id=item["operation_id"],expected_revision=1)
        m=material(item,2)
        h=recovery.OfflineRecoveryBatchHost(uid(),[item,tri,m])
        apply(h,item)
        apply(h,tri)
        obj=h._collection().objects["K06F_ModifierKept"]
        pointer=obj.modifiers[0].as_pointer()
        prepare(h,m)
        prior,inventory=h._read(),recovery._inventory()
        fail_after(h,"_apply_appearance")
        results.append(check_rollback(h,m,prior,inventory,True))
        assert len(obj.data.materials)==0 and obj.modifiers[0].as_pointer()==pointer
        assert obj["bc_revision"]==2 and h._evaluated[item["operation_id"]]["faces"]==252

        # A lost local success receipt is not a failed write: replay reconciles
        # as applied and must not compensate or create another object.
        item=box("K06F_Receipt")
        m=material(item)
        h=recovery.OfflineRecoveryBatchHost(uid(),[item,m])
        prepare(h,item)
        h.execute_local(item["operation_id"])  # fixture discards success receipt
        committed=h._read()
        inventory=recovery._inventory()
        replay=h.execute_local(item["operation_id"])
        assert replay=={"execute":False,"state":"applied"}
        assert h._read()==committed and recovery._inventory()==inventory
        apply(h,m)
        assert h.status_local()["state"]=="applied"
        print("K06F_BLENDER_RECEIPT_REPLAY_OK",bpy.app.version_string)

        # Inventory drift before claim must block without applying.
        item=box("K06F_PreclaimDrift")
        h=recovery.OfflineRecoveryBatchHost(uid(),[item])
        prepare(h,item)
        bpy.data.meshes.new("K06F_ExternalOrphan")
        expect("wrong_scene",lambda:h.execute_local(item["operation_id"]))
        assert h.status_local()["state"]=="stopped"
        assert bpy.data.objects.get("K06F_PreclaimDrift") is None
        print("K06F_BLENDER_COMPENSATION_OK",bpy.app.version_string,json.dumps(results))

        # A post-write extra untracked ID means the target inventory is not
        # exact. Keep both objects as uncertain evidence; do not guess.
        item=box("K06F_Unknown")
        later=box("K06F_UnknownLater")
        h=recovery.OfflineRecoveryBatchHost(uid(),[item,later])
        prepare(h,item)
        original=h._apply
        def orphan_fault(*args):
            original(*args)
            bpy.data.meshes.new("K06F_UnknownOrphan")
            raise RuntimeError("synthetic partial unexpected write")
        h._apply=orphan_fault
        expect("outcome_unknown",lambda:h.execute_local(item["operation_id"]))
        assert bpy.data.objects.get("K06F_Unknown") is not None
        assert bpy.data.meshes.get("K06F_UnknownOrphan") is not None
    else:
        # Isolated separate process: inverse itself fails mid-operation.
        item=box("K06F_InverseFailure")
        later=box("K06F_InverseFailureLater")
        h=recovery.OfflineRecoveryBatchHost(uid(),[item,later])
        prepare(h,item)
        fail_after(h,"_apply")
        def interrupted_inverse(operation,row,prior_records,prior_revision):
            obj=h._collection().objects[row["name"]]
            h._collection().objects.unlink(obj)  # fixture leaves partial inverse
            raise RuntimeError("synthetic interrupted compensation")
        h._inverse=interrupted_inverse
        expect("outcome_unknown",lambda:h.execute_local(item["operation_id"]))
        assert bpy.data.objects.get("K06F_InverseFailure") is not None

    state=h.status_local()
    assert state["state"]=="outcome_unknown"
    assert [step["state"] for step in state["steps"]]==["outcome_unknown","skipped"]
    expect("outcome_unknown",lambda:h.execute_local(item["operation_id"]))
    expect("outcome_unknown",lambda:base.OfflineBatchHost(uid(),[later]))
    assert bpy.data.objects.get(later["args"]["name"]) is None
    check_baseline()
    print("K06F_BLENDER_UNKNOWN_LOCK_OK",bpy.app.version_string,mode)
finally:
    # Synthetic test cleanup only, including unlinked fixture orphan objects.
    for obj in list(bpy.data.objects):
        if obj.as_pointer() not in original_inventory["objects"]:
            bpy.data.objects.remove(obj,do_unlink=True)
    for mesh in list(bpy.data.meshes):
        if mesh.as_pointer() not in original_inventory["meshes"]:
            assert mesh.users==0
            bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        if mat.as_pointer() not in original_inventory["materials"]:
            assert mat.users==0
            bpy.data.materials.remove(mat)
    for coll in list(bpy.data.collections):
        if coll.as_pointer() not in original_inventory["collections"]:
            assert len(coll.objects)==0
            bpy.data.collections.remove(coll)
assert baseline_fingerprint()==baseline
assert recovery._inventory()==original_inventory
print("K06F_BLENDER_CLEANUP_OK",bpy.app.version_string,mode)
