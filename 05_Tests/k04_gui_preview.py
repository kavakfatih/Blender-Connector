"""Dedicated factory GUI entrypoint for a local-only K04 preview harness.

No tunnel, no API credentials, no auto start or auto approval. Use local buttons.
"""
import bpy
import sys
import uuid
from pathlib import Path
sys.dont_write_bytecode = True
if (bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv
        or "--disable-autoexec" not in sys.argv):
    raise RuntimeError("Fresh dedicated factory GUI required")
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"04_Blender_Addon"))
from blender_connector import k04_ui as ui


class BC_K04_OT_test_plan(bpy.types.Operator):
    bl_idname = "connector.k04_test_plan"
    bl_label = "Create local test plan Ø100 x 20 mm"

    def execute(self, context):
        try:
            rt=ui._runtime
            rt.transport.require_active()
            if rt.pending() or rt.host.result_local():
                return {"CANCELLED"}
            op=str(uuid.uuid4())
            rt.host.plan(dict(rt.host.status(),request_id=op,name="BC_K04_GUI_Cylinder",
                              diameter_mm=100,height_mm=20))
            return {"FINISHED"}
        except Exception:
            return {"CANCELLED"}


class BC_K04_OT_test_apply(bpy.types.Operator):
    bl_idname = "connector.k04_test_apply"
    bl_label = "Apply locally approved test plan"

    def execute(self, context):
        try:
            rt=ui._runtime
            rt.transport.require_active()
            plan=rt.pending()
            if not plan or plan["state"]!="approved":
                return {"CANCELLED"}
            rt.host.apply(plan["operation_id"])
            return {"FINISHED"}
        except Exception:
            return {"CANCELLED"}


class BC_K04_PT_preview(bpy.types.Panel):
    bl_idname="BC_K04_PT_preview"
    bl_label="K04 | Local GUI test only"
    bl_space_type="VIEW_3D"
    bl_region_type="UI"
    bl_category="Connector"

    def draw(self, context):
        rt=ui._runtime
        if not rt or not rt.transport.server:
            self.layout.label(text="Start the dedicated pilot above")
            return
        try:
            plan=rt.pending()
            result=rt.host.result_local()
            if result:
                self.layout.label(text="Local synthetic test applied")
            elif not plan:
                self.layout.operator("connector.k04_test_plan")
            elif plan["state"]=="approved":
                self.layout.operator("connector.k04_test_apply")
            else:
                self.layout.label(text="Approve or cancel above")
        except Exception:
            self.layout.label(text="Unavailable",icon="ERROR")


ui.register_candidate()
for cls in (BC_K04_OT_test_plan,BC_K04_OT_test_apply,BC_K04_PT_preview):
    bpy.utils.register_class(cls)
print("K04_LOCAL_GUI_PREVIEW_READY")
