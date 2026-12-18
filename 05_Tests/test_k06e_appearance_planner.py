"""Pure K06e1 schema, eligibility, plan and geometry verification tests."""
from dataclasses import replace
import importlib
import json
from pathlib import Path
import sys
import types
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1] / "04_Blender_Addon" / "blender_connector"
pkg = types.ModuleType("k06e_appearance_candidate")
pkg.__path__ = [str(ROOT)]
sys.modules[pkg.__name__] = pkg
appearance = importlib.import_module(pkg.__name__ + ".appearance_planner")
planner = importlib.import_module(pkg.__name__ + ".transform_planner")
gate = importlib.import_module(pkg.__name__ + ".write_gate")


def uid():
    return str(uuid.uuid4())


BOX = {"name":"Box", "width_mm":20, "depth_mm":30, "height_mm":40}
CYL = {"name":"Cyl", "diameter_mm":100, "height_mm":20}
SPHERE = {"name":"Sphere", "diameter_mm":35}
COLOR = {"red":.25,"green":.3,"blue":.8,"metallic":.75,"roughness":.35}


def state(primitive="create_box", creation=BOX):
    v,f,sig = appearance.primitive_evidence(primitive, creation)
    return planner.OwnedObjectSnapshot(
        object_id=uid(), collection_id=uid(), revision=1, mesh_signature=sig,
        local_dimensions_mm=tuple(round(x,4) for x in appearance._dimensions(v)),
        location_mm=(0.,0.,0.), rotation_deg=(0.,0.,0.), scale=(1.,1.,1.),
        object_tag_valid=True, collection_tag_valid=True, revision_tag_valid=True,
        collection_count=1, collection_users=1, object_users=1, mesh_users=1,
        is_scene_object=True, is_mesh=True, is_library_linked=False, has_parent=False,
        modifier_count=0, constraint_count=0, has_animation=False,
        has_shape_keys=False, material_count=0, in_object_mode=True, origin_centered=True)


def args(s, **fields):
    return {"request_id":uid(), "object_id":s.object_id,
            "expected_revision":s.revision, **fields}


class AppearanceTests(unittest.TestCase):
    def rejected(self, code, call):
        with self.assertRaises(gate.GateError) as err:
            call()
        self.assertEqual(str(err.exception), code)

    def test_allowlist(self):
        self.assertEqual(appearance.operation_names(),
                         ("add_bevel","add_triangulate","assign_material"))
        with self.assertRaises(TypeError):
            appearance.REGISTRY["arbitrary_nodes"] = None
        self.rejected("unknown_operation", lambda: appearance.validate_payload(
            "execute_python", {}))
        self.assertFalse(hasattr(appearance,"bpy"))

    def test_material_schema_exact_numeric_fields(self):
        s = state()
        original = args(s, **COLOR)
        p = appearance.validate_payload("assign_material", original)
        self.assertEqual(p["red"], .25)
        p["red"] = .1
        self.assertEqual(original["red"], .25)
        for field in ("red","green","blue","metallic","roughness"):
            for value in (True, None, "0.5", float("nan"), float("inf"), -1, 1.01, 10**400):
                self.rejected("invalid_input", lambda: appearance.validate_payload(
                    "assign_material", {**original,field:value}))
        for key in ("texture_path","node_graph","shader","alpha","name"):
            self.rejected("invalid_input", lambda: appearance.validate_payload(
                "assign_material", {**original,key:"x"}))

    def test_bevel_schema_exact_integral_segments(self):
        s=state()
        valid=args(s,width_mm=1.0,segments=4)
        for value in (0,5,True,2.0,2.5,"2"):
            self.rejected("invalid_input", lambda: appearance.validate_payload(
                "add_bevel", {**valid,"segments":value}))
        for value in (0,.099,5.001,float("inf"),10**400):
            self.rejected("invalid_input", lambda: appearance.validate_payload(
                "add_bevel",{**valid,"width_mm":value}))

    def test_triangulate_has_no_free_modifier_parameters(self):
        s=state()
        original=args(s)
        for key in ("type","quad_method","ngon_method","min_vertices","script"):
            self.rejected("invalid_input", lambda: appearance.validate_payload(
                "add_triangulate",{**original,key:"x"}))

    def test_plan_binds_material_and_snapshot(self):
        s=state()
        request=args(s,**COLOR)
        p=appearance.plan_appearance("assign_material",request,s,"create_box",BOX)
        self.assertEqual(p,appearance.plan_appearance("assign_material",request,s,"create_box",BOX))
        self.assertEqual(p.next_revision,2)
        params=json.loads(p.parameters_json)
        self.assertEqual(params["base_color"],[.25,.3,.8,1.])
        self.assertEqual(params["material_name"],"BC_K06E_"+request["request_id"])
        self.assertNotEqual(p.plan_hash,appearance.plan_appearance(
            "assign_material",{**request,"roughness":.4},s,"create_box",BOX).plan_hash)
        self.assertNotEqual(p.plan_hash,appearance.plan_appearance(
            "assign_material",request,replace(s,location_mm=(2.,0.,0.)),"create_box",BOX).plan_hash)

    def test_wrong_identity_and_revision(self):
        s=state()
        request=args(s)
        self.rejected("wrong_object",lambda:appearance.plan_appearance(
            "add_triangulate",{**request,"object_id":uid()},s,"create_box",BOX))
        self.rejected("stale_revision",lambda:appearance.plan_appearance(
            "add_triangulate",{**request,"expected_revision":2},s,"create_box",BOX))
        for rev in (True,0,-1,2147483647):
            self.rejected("invalid_input",lambda:appearance.validate_payload(
                "add_triangulate",{**request,"expected_revision":rev}))

    def test_pristine_owned_only(self):
        s=state()
        request=args(s)
        for change in ({"object_tag_valid":False},{"collection_users":2},{"object_users":2},
                       {"mesh_users":2},{"collection_count":2},{"has_parent":True},
                       {"is_library_linked":True},{"has_animation":True},
                       {"has_shape_keys":True},{"modifier_count":1},{"material_count":1}):
            self.rejected("ownership_violation",lambda:appearance.plan_appearance(
                "add_triangulate",request,replace(s,**change),"create_box",BOX))

    def test_creation_evidence_matches_actual_geometry(self):
        s=state()
        for creation in ({**BOX,"width_mm":21}, {**BOX,"height_mm":40.1}):
            self.rejected("geometry_mismatch",lambda:appearance.plan_appearance(
                "add_triangulate",args(s),s,"create_box",creation))
        self.rejected("geometry_mismatch",lambda:appearance.plan_appearance(
            "add_triangulate",args(s),replace(s,mesh_signature="a"*64),"create_box",BOX))

    def test_bevel_box_unscaled_and_clearance(self):
        s=state()
        p=appearance.plan_appearance("add_bevel",args(s,width_mm=1.5,segments=3),
                                      s,"create_box",BOX)
        self.assertEqual(json.loads(p.parameters_json)["width_m"], .0015)
        self.assertEqual(p.vertex_cap,512)
        self.rejected("unsupported_geometry",lambda:appearance.plan_appearance(
            "add_bevel",args(s,width_mm=1,segments=2),replace(s,scale=(2.,1.,1.)),
            "create_box",BOX))
        c=state("create_cylinder",CYL)
        self.rejected("unsupported_geometry",lambda:appearance.plan_appearance(
            "add_bevel",args(c,width_mm=1,segments=2),c,"create_cylinder",CYL))
        small={**BOX,"width_mm":4}
        t=state("create_box",small)
        self.rejected("modifier_out_of_bounds",lambda:appearance.plan_appearance(
            "add_bevel",args(t,width_mm=2,segments=2),t,"create_box",small))

    def test_triangulation_budget_and_evaluated_geometry(self):
        s=state()
        p=appearance.plan_appearance("add_triangulate",args(s),s,"create_box",BOX)
        v,f,_=appearance.primitive_evidence("create_box",BOX)
        tris=tuple((face[0],face[j],face[j+1]) for face in f
                   for j in range(1,len(face)-1))
        self.assertEqual(p.face_cap,12)
        self.assertEqual(appearance.verify_evaluated(p,"create_box",BOX,v,tris)["faces"],12)
        self.rejected("commit_mismatch",lambda:appearance.verify_evaluated(
            p,"create_box",BOX,v,f))
        self.rejected("geometry_invalid",lambda:appearance.verify_evaluated(
            p,"create_box",BOX,v,tris[:-1]))
        c=state("create_cylinder",CYL)
        cp=appearance.plan_appearance("add_triangulate",args(c),c,"create_cylinder",CYL)
        self.assertEqual(cp.face_cap,252)
        t=state("create_uv_sphere",SPHERE)
        sp=appearance.plan_appearance("add_triangulate",args(t),t,"create_uv_sphere",SPHERE)
        self.assertEqual(sp.face_cap,960)
        cone={"name":"Cone","base_diameter_mm":50,"top_diameter_mm":0,"height_mm":40}
        c=state("create_cone",cone)
        cp=appearance.plan_appearance("add_triangulate",args(c),c,"create_cone",cone)
        self.assertEqual(cp.face_cap,126)

    def test_material_does_not_change_geometry(self):
        s=state()
        p=appearance.plan_appearance("assign_material",args(s,**COLOR),s,"create_box",BOX)
        v,f,_=appearance.primitive_evidence("create_box",BOX)
        self.assertEqual(appearance.verify_evaluated(p,"create_box",BOX,v,f)["faces"],6)
        self.rejected("commit_mismatch",lambda:appearance.verify_evaluated(
            p,"create_box",BOX,tuple((x*2,y,z) for x,y,z in v),f))
        self.rejected("commit_mismatch",lambda:appearance.verify_evaluated(
            replace(p,face_cap=100),"create_box",BOX,v,f))

    def test_bevel_rejects_unchanged_and_over_budget(self):
        s=state()
        p=appearance.plan_appearance("add_bevel",args(s,width_mm=1,segments=2),
                                     s,"create_box",BOX)
        v,f,_=appearance.primitive_evidence("create_box",BOX)
        self.rejected("commit_mismatch",lambda:appearance.verify_evaluated(
            p,"create_box",BOX,v,f))
        self.rejected("geometry_invalid",lambda:appearance.verify_evaluated(
            p,"create_box",BOX,v*100,f))


if __name__ == "__main__":
    unittest.main()
