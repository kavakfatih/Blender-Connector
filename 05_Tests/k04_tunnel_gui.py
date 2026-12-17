"""Dedicated GUI entrypoint for explicit BC-TEST-014 local acceptance only."""
import bpy
import json
import sys
from pathlib import Path
sys.dont_write_bytecode = True
if (bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv
        or "--disable-autoexec" not in sys.argv):
    raise RuntimeError("Fresh dedicated factory GUI required")
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"04_Blender_Addon"))
from blender_connector import k04_ui as ui


class BC_K04_OT_pair_local(bpy.types.Operator):
    bl_idname = "connector.k04_pair_local"
    bl_label = "Copy temporary local K04 pairing"
    bl_description = "Restricted local PowerShell only; clear clipboard and history after use"

    def invoke(self, context, event):
        try:
            rt=ui._runtime
            rt.transport.require_active()
            self._session=rt.host.session
            return context.window_manager.invoke_confirm(self,event)
        except Exception:
            return {"CANCELLED"}

    def execute(self, context):
        captured=getattr(self,"_session",None)
        self._session=None
        try:
            rt=ui._runtime
            rt.transport.require_active()
            if not captured or captured!=rt.host.session:
                return {"CANCELLED"}
            context.window_manager.clipboard=json.dumps({
                "protocol":"bc-write-v4","endpoint":rt.transport.endpoint,"token":rt.transport.token})
        except Exception:
            return {"CANCELLED"}
        self.report({"INFO"},"Pairing copied locally; clear clipboard history after use.")
        return {"FINISHED"}


class BC_K04_PT_pair(bpy.types.Panel):
    bl_idname="BC_K04_PT_pair"
    bl_label="K04 | Controlled tunnel acceptance"
    bl_space_type="VIEW_3D"
    bl_region_type="UI"
    bl_category="Connector"

    def draw(self, context):
        self.layout.label(text="One synthetic cylinder; local approval required")
        rt=ui._runtime
        if rt and rt.transport.server:
            self.layout.operator("connector.k04_pair_local")
        else:
            self.layout.label(text="Start a dedicated pilot first")


ui.register_candidate()
for cls in (BC_K04_OT_pair_local, BC_K04_PT_pair):
    bpy.utils.register_class(cls)
print("K04_TUNNEL_GUI_READY")
