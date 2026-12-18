"""K06e1 real Blender parity fixture for fixed material and two modifiers.

Creates eight isolated K06d primitives with one-shot creation approval.
New appearance operations are executed only by this trusted test fixture,
after local planning, not by the batch host or any MCP/runtime adapter.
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
package=types.ModuleType("bc_k06e_embedded")
package.__path__=[str(root)]
sys.modules[package.__name__]=package
host_module=importlib.import_module(package.__name__+".offline_batch_host")
appearance=importlib.import_module(package.__name__+".appearance_planner")
gate=importlib.import_module(package.__name__+".write_gate")
scene=bpy.context.scene


def uid():
    return str(uuid.uuid4())


def expect(code,fn):
    try:
        fn()
    except gate.GateError as exc:
        assert str(exc)==code,(code,str(exc))
    else:
        raise AssertionError("expected "+code)


def fingerprint():
    return {obj.as_pointer():(obj.name,tuple(obj.location),tuple(obj.rotation_euler),
                              tuple(obj.scale),tuple(c.as_pointer() for c in obj.users_collection),
                              obj.data.as_pointer() if obj.data else None)
            for obj in scene.objects}


def coords(mesh):
    return (tuple(tuple(float(x) or 0. for x in v.co) for v in mesh.vertices),
            tuple(tuple(p.vertices) for p in mesh.polygons))


def near(actual, expected, tol=1e-6):
    assert abs(actual-expected)<=tol,(actual,expected)


def box(name):
    return dict(name=name,width_mm=20,depth_mm=30,height_mm=40)


def creation(primitive, args):
    return {"operation_id":uid(),"operation":primitive,"args":args}


fixtures=[
    (creation("create_box",box("K06E_Material")),"assign_material",
     dict(red=.22,green=.36,blue=.65,metallic=.85,roughness=.32)),
    (creation("create_box",box("K06E_Bevel1")),"add_bevel",dict(width_mm=1,segments=1)),
    (creation("create_box",box("K06E_Bevel2")),"add_bevel",dict(width_mm=1.5,segments=2)),
    (creation("create_box",box("K06E_Bevel4")),"add_bevel",dict(width_mm=2,segments=4)),
    (creation("create_box",box("K06E_TriBox")),"add_triangulate",{}),
    (creation("create_cylinder",dict(name="K06E_TriCyl",diameter_mm=100,height_mm=20)),
     "add_triangulate",{}),
    (creation("create_uv_sphere",dict(name="K06E_TriSphere",diameter_mm=35)),
     "add_triangulate",{}),
    (creation("create_cone",dict(name="K06E_TriCone",base_diameter_mm=50,top_diameter_mm=0,height_mm=40)),
     "add_triangulate",{}),
]
baseline=fingerprint()
baseline_meshes={item.as_pointer() for item in bpy.data.meshes}
baseline_collections={item.as_pointer() for item in bpy.data.collections}
baseline_materials={item.as_pointer() for item in bpy.data.materials}
baseline_scenes={item.as_pointer() for item in bpy.data.scenes}
results=[]

try:
    host=host_module.OfflineBatchHost(uid(),[spec[0] for spec in fixtures])
    for entry,_,_ in fixtures:
        op_id=entry["operation_id"]
        preview=host.prepare_local(op_id)
        host.approve_local(op_id,preview["approval_hash"])
        assert host.execute_local(op_id)["state"]=="applied"
    assert host.status_local()["state"]=="applied"
    collection=host._collection()
    assert len(collection.objects)==len(fixtures)
    for entry,operation,fields in fixtures:
        obj=collection.objects[entry["args"]["name"]]
        before=host._record(obj,collection)
        snapshot=host_module._snapshot(before,host._collection_id)
        args={"request_id":uid(),"object_id":before["id"],
              "expected_revision":before["revision"],**fields}
        plan=appearance.plan_appearance(operation,args,snapshot,entry["operation"],entry["args"])
        # The fixture reads the exact pristine object again immediately before mutation.
        assert host._record(obj,collection)==before
        params=json.loads(plan.parameters_json)
        if operation=="assign_material":
            assert bpy.data.materials.get(params["material_name"]) is None
            material=bpy.data.materials.new(params["material_name"])
            material.use_nodes=True
            material.diffuse_color=params["base_color"]
            nodes=material.node_tree.nodes
            # Use the default fixed Blender graph; no arbitrary node creation.
            assert sorted(node.type for node in nodes)==["BSDF_PRINCIPLED","OUTPUT_MATERIAL"]
            bsdf=next(n for n in nodes if n.type=="BSDF_PRINCIPLED")
            output=next(n for n in nodes if n.type=="OUTPUT_MATERIAL")
            bsdf.inputs["Base Color"].default_value=params["base_color"]
            bsdf.inputs["Metallic"].default_value=params["metallic"]
            bsdf.inputs["Roughness"].default_value=params["roughness"]
            obj.data.materials.append(material)
            assert len(obj.data.materials)==1 and obj.data.materials[0]==material
            assert material.users==1 and material.library is None
            for actual,wanted in zip(bsdf.inputs["Base Color"].default_value,params["base_color"]):
                near(actual,wanted)
            for actual,wanted in zip(material.diffuse_color,params["base_color"]):
                near(actual,wanted)
            near(bsdf.inputs["Metallic"].default_value,params["metallic"])
            near(bsdf.inputs["Roughness"].default_value,params["roughness"])
            links=material.node_tree.links
            assert len(links)==1 and links[0].from_node==bsdf and links[0].to_node==output
            assert links[0].from_socket.name=="BSDF" and links[0].to_socket.name=="Surface"
            assert len(obj.modifiers)==0
        elif operation=="add_bevel":
            mod=obj.modifiers.new("BC_K06E_"+args["request_id"],"BEVEL")
            mod.affect="EDGES"
            mod.offset_type="OFFSET"
            mod.width=params["width_m"]
            mod.segments=params["segments"]
            mod.profile=params["profile"]
            mod.limit_method="ANGLE"
            mod.angle_limit=params["angle_limit"]
            mod.use_clamp_overlap=True
            assert len(obj.modifiers)==1 and mod.type=="BEVEL" and mod.affect=="EDGES"
            assert mod.offset_type=="OFFSET" and mod.limit_method=="ANGLE"
            assert mod.segments==params["segments"] and mod.use_clamp_overlap
            near(mod.width,params["width_m"])
            near(mod.profile,params["profile"])
            near(mod.angle_limit,params["angle_limit"])
            assert len(obj.data.materials)==0
        else:
            mod=obj.modifiers.new("BC_K06E_"+args["request_id"],"TRIANGULATE")
            mod.quad_method="FIXED"
            mod.ngon_method="CLIP"
            mod.min_vertices=4
            assert len(obj.modifiers)==1 and mod.type=="TRIANGULATE"
            assert mod.quad_method=="FIXED" and mod.ngon_method=="CLIP" and mod.min_vertices==4
            assert len(obj.data.materials)==0

        bpy.context.view_layer.update()
        evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
        evaluated_mesh=evaluated.to_mesh()
        try:
            assert len(evaluated_mesh.vertices)<=plan.vertex_cap
            assert len(evaluated_mesh.polygons)<=plan.face_cap
            assert len(evaluated_mesh.loops)<=appearance.MAX_EVAL_LOOPS
            v,f=coords(evaluated_mesh)
            metrics=appearance.verify_evaluated(plan,entry["operation"],entry["args"],v,f)
        finally:
            evaluated.to_mesh_clear()
        # Non-destructive modifier: original data and original transform unchanged.
        base_v,base_f=coords(obj.data)
        assert (base_v,base_f)==(before["vertices"],before["faces"])
        assert obj.as_pointer()==host._objects[before["id"]][0]
        assert obj.data.as_pointer()==host._objects[before["id"]][1]
        assert tuple(obj.location)==before["location"]
        assert tuple(obj.rotation_euler)==before["rotation"]
        assert tuple(obj.scale)==before["scale"]
        assert obj.users==1 and obj.data.users==1
        assert tuple(obj.users_collection)==(collection,)
        # New appearance writes intentionally not settled in K06d's ledger.
        # Verify the decorated object fails the previous pristine eligibility gate.
        expect("ownership_violation",lambda:host._record(obj,collection))
        results.append({"operation":operation,"primitive":entry["operation"],
                        "parameters":params,"metrics":metrics})
        now=fingerprint()
        assert all(now[key]==value for key,value in baseline.items())
    print("K06E_BLENDER_APPEARANCE_OK",bpy.app.version_string,json.dumps(results,sort_keys=True))
finally:
    # Test fixture only: no connector deletion operation.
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
assert {item.as_pointer() for item in bpy.data.meshes}==baseline_meshes
assert {item.as_pointer() for item in bpy.data.materials}==baseline_materials
assert {item.as_pointer() for item in bpy.data.collections}==baseline_collections
assert {item.as_pointer() for item in bpy.data.scenes}==baseline_scenes
assert not bpy.data.filepath
print("K06E_BLENDER_CLEANUP_OK",bpy.app.version_string)
