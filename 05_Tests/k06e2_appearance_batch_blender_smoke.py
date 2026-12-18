"""K06e2 real Blender mixed batch with one-shot approval and fault isolation."""
import importlib
import json
from pathlib import Path
import sys
import types
import uuid

import bpy

assert bpy.app.background and not bpy.data.filepath
root=Path(__file__).resolve().parents[1]/"04_Blender_Addon"/"blender_connector"
pkg=types.ModuleType("bc_k06e2_embedded")
pkg.__path__=[str(root)]
sys.modules[pkg.__name__]=pkg
base=importlib.import_module(pkg.__name__+".offline_batch_host")
host_module=importlib.import_module(pkg.__name__+".offline_appearance_batch_host")
gate=importlib.import_module(pkg.__name__+".write_gate")
scene=bpy.context.scene


def uid():
    return str(uuid.uuid4())


def new(operation, **args):
    op_id=uid()
    if not operation.startswith("create_"):
        args["request_id"]=op_id
    return {"operation_id":op_id,"operation":operation,"args":args}


def box(name):
    return new("create_box",name=name,width_mm=20,depth_mm=30,height_mm=40)


def material(creation,revision=1):
    return new("assign_material",object_id=creation["operation_id"],expected_revision=revision,
               red=.22,green=.36,blue=.65,metallic=.85,roughness=.32)


def bevel(creation,revision=1):
    return new("add_bevel",object_id=creation["operation_id"],expected_revision=revision,
               width_mm=1.5,segments=2)


def expect(code, fn):
    try:
        fn()
    except gate.GateError as exc:
        assert str(exc)==code,(code,str(exc))
    else:
        raise AssertionError("Expected "+code)


def fingerprint():
    return {obj.as_pointer():(obj.name,tuple(obj.location),tuple(obj.rotation_euler),
                              tuple(obj.scale),tuple(c.as_pointer() for c in obj.users_collection),
                              obj.data.as_pointer() if obj.data else None)
            for obj in scene.objects}


baseline=fingerprint()
baseline_meshes={m.as_pointer() for m in bpy.data.meshes}
baseline_collections={c.as_pointer() for c in bpy.data.collections}
baseline_materials={m.as_pointer() for m in bpy.data.materials}
baseline_scenes={s.as_pointer() for s in bpy.data.scenes}


def check_baseline():
    actual=fingerprint()
    assert all(actual[k]==v for k,v in baseline.items())
    assert {s.as_pointer() for s in bpy.data.scenes}==baseline_scenes
    assert not bpy.data.filepath


def prepare(host,step):
    op_id=step["operation_id"]
    result=host.prepare_local(op_id)
    expect("conflict",lambda:host.approve_local(op_id,"0"*64))
    host.approve_local(op_id,result["approval_hash"])
    return result


def apply(host,step):
    p=prepare(host,step)
    # Mutating the detached appearance preview must not change applied evidence.
    if p.get("material") is not None:
        p["material"]["roughness"]=0.99
    result=host.execute_local(step["operation_id"])
    assert result["execute"] and result["state"]=="applied"
    assert not host.execute_local(step["operation_id"])["execute"]
    check_baseline()
    return result


try:
    a=box("K06E2_Box")
    translate=new("set_translation",object_id=a["operation_id"],expected_revision=1,
                  x_mm=120,y_mm=0,z_mm=0)
    mat_a=material(a,2)
    bevel_a=bevel(a,3)
    b=new("create_cylinder",name="K06E2_Cylinder",diameter_mm=100,height_mm=20)
    tri=new("add_triangulate",object_id=b["operation_id"],expected_revision=1)
    mat_b=material(b,2)
    sphere=new("create_uv_sphere",name="K06E2_Sphere",diameter_mm=35)
    steps=[a,translate,mat_a,bevel_a,b,tri,mat_b,sphere]
    host=host_module.OfflineAppearanceBatchHost(uid(),steps)
    expect("approval_required",lambda:host.execute_local(a["operation_id"]))
    out=[]
    for step in steps:
        r=apply(host,step)
        out.append({"operation":step["operation"],"revision":r["status"]["revision"],
                    "evaluated_local_metrics":r.get("evaluated_local_metrics")})
    assert host.status_local()["state"]=="applied"
    assert host.status_local()["revision"]==8
    coll=host._collection()
    obj_a=coll.objects["K06E2_Box"]
    obj_b=coll.objects["K06E2_Cylinder"]
    assert len(obj_a.data.vertices)==8 and len(obj_a.data.polygons)==6
    assert len(obj_b.data.vertices)==128 and len(obj_b.data.polygons)==66
    assert obj_a["bc_revision"]==4 and obj_b["bc_revision"]==3
    for obj in (obj_a,obj_b):
        assert len(obj.modifiers)==1 and len(obj.data.materials)==1
        mat=obj.data.materials[0]
        bsdf=next(node for node in mat.node_tree.nodes if node.type=="BSDF_PRINCIPLED")
        assert abs(bsdf.inputs["Roughness"].default_value-.32)<1e-6
    assert out[3]["evaluated_local_metrics"]["vertices"]==56
    assert out[3]["evaluated_local_metrics"]["faces"]==54
    assert out[6]["evaluated_local_metrics"]["faces"]==252
    print("K06E2_BLENDER_BATCH_OK",bpy.app.version_string,json.dumps(out,sort_keys=True))

    # Conservative *aggregate* budget prevents the third bevel, even though
    # each single modifier is allowed. Two spheres + three boxes = 5 creates;
    # three bevels = 8 steps; final reserve would exceed 2048 vertices.
    a1,a2,a3=[box("K06E2_Budget"+str(i)) for i in range(3)]
    s1=new("create_uv_sphere",name="K06E2_BudgetSphere1",diameter_mm=35)
    s2=new("create_uv_sphere",name="K06E2_BudgetSphere2",diameter_mm=35)
    steps=[a1,a2,a3,s1,s2,bevel(a1),bevel(a2),bevel(a3)]
    h2=host_module.OfflineAppearanceBatchHost(uid(),steps)
    for step in steps[:-1]:
        apply(h2,step)
    expect("limit_reached",lambda:h2.prepare_local(steps[-1]["operation_id"]))
    assert len(h2._collection().objects["K06E2_Budget2"].modifiers)==0
    assert h2.revoke_local()["state"]=="partial"

    # A decorated target cannot receive a duplicate material or a transform.
    a=box("K06E2_Duplicate")
    m=material(a)
    duplicate=material(a,2)
    h3=host_module.OfflineAppearanceBatchHost(uid(),[a,m,duplicate])
    apply(h3,a)
    apply(h3,m)
    expect("ownership_violation",lambda:h3.prepare_local(duplicate["operation_id"]))
    assert len(h3._collection().objects["K06E2_Duplicate"].data.materials)==1
    h3.revoke_local()

    a=box("K06E2_TransformDenied")
    m=material(a)
    move=new("set_translation",object_id=a["operation_id"],expected_revision=2,
             x_mm=90,y_mm=0,z_mm=0)
    h4=host_module.OfflineAppearanceBatchHost(uid(),[a,m,move])
    apply(h4,a)
    apply(h4,m)
    expect("unsupported_geometry",lambda:h4.prepare_local(move["operation_id"]))
    assert tuple(h4._collection().objects["K06E2_TransformDenied"].location)==(0.,0.,0.)
    h4.revoke_local()

    # Mutation of a previous approved material after a later preview closes
    # the batch before the next operation can claim.
    a=box("K06E2_Drift")
    m=material(a)
    b=bevel(a,2)
    h5=host_module.OfflineAppearanceBatchHost(uid(),[a,m,b])
    apply(h5,a)
    apply(h5,m)
    prepare(h5,b)
    obj=h5._collection().objects["K06E2_Drift"]
    bsdf=next(n for n in obj.data.materials[0].node_tree.nodes if n.type=="BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value=.6
    expect("ownership_violation",lambda:h5.execute_local(b["operation_id"]))
    assert h5.status_local()["state"]=="partial" and len(obj.modifiers)==0

    # A generated material name collision arising after approval is rejected
    # without assigning a material or entering unknown completion.
    a=box("K06E2_Collision")
    m=material(a)
    h6=host_module.OfflineAppearanceBatchHost(uid(),[a,m])
    apply(h6,a)
    preview=prepare(h6,m)
    bpy.data.materials.new(preview["material"]["name"])
    expect("name_collision",lambda:h6.execute_local(m["operation_id"]))
    assert len(h6._collection().objects["K06E2_Collision"].data.materials)==0
    assert h6.status_local()["state"]=="partial"

    # Fixture-only post-write exception: actual appearance was written, no
    # successful settlement. Later step and new hosts must be locked out.
    a=box("K06E2_Fault")
    m=material(a)
    b=bevel(a,2)
    h7=host_module.OfflineAppearanceBatchHost(uid(),[a,m,b])
    apply(h7,a)
    prepare(h7,m)
    actual_apply=h7._apply_appearance
    def fixture_failure(plan,row):
        actual_apply(plan,row)
        raise RuntimeError("synthetic post-write fault")
    h7._apply_appearance=fixture_failure
    expect("outcome_unknown",lambda:h7.execute_local(m["operation_id"]))
    status=h7.status_local()
    assert status["state"]=="outcome_unknown"
    assert [x["state"] for x in status["steps"]]==["applied","outcome_unknown","skipped"]
    assert len(h7._collection().objects["K06E2_Fault"].data.materials)==1
    assert len(h7._collection().objects["K06E2_Fault"].modifiers)==0
    expect("outcome_unknown",lambda:h7.execute_local(m["operation_id"]))
    expect("outcome_unknown",lambda:base.OfflineBatchHost(uid(),[a]))
    check_baseline()
    print("K06E2_BLENDER_FAULT_LOCK_OK",bpy.app.version_string)
finally:
    # Dedicated test harness only. No delete operation is provided by the host.
    for obj in list(scene.objects):
        if obj.as_pointer() not in baseline:
            bpy.data.objects.remove(obj,do_unlink=True)
    for mesh in list(bpy.data.meshes):
        if mesh.as_pointer() not in baseline_meshes:
            assert mesh.users==0
            bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        if mat.as_pointer() not in baseline_materials:
            assert mat.users==0
            bpy.data.materials.remove(mat)
    for coll in list(bpy.data.collections):
        if coll.as_pointer() not in baseline_collections:
            assert len(coll.objects)==0
            bpy.data.collections.remove(coll)
assert fingerprint()==baseline
assert {m.as_pointer() for m in bpy.data.meshes}==baseline_meshes
assert {c.as_pointer() for c in bpy.data.collections}==baseline_collections
assert {m.as_pointer() for m in bpy.data.materials}==baseline_materials
assert {s.as_pointer() for s in bpy.data.scenes}==baseline_scenes
assert not bpy.data.filepath
print("K06E2_BLENDER_CLEANUP_OK",bpy.app.version_string)
