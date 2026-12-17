"""BC-TEST-013: explicit factory GUI entry for the plan-only tunnel candidate."""
import bpy
import json
from pathlib import Path
import sys

if bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("Dedicated unsaved factory GUI required")
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"04_Blender_Addon"))
from blender_connector import pilot_ui


class BC_K01_OT_pair_local(bpy.types.Operator):
    bl_idname="connector.k01_pair_local"
    bl_label="Copy temporary local pairing"
    bl_description="Local PowerShell only. Do not share in chat. Clear clipboard and history after use."

    def invoke(self,context,event):
        return context.window_manager.invoke_confirm(self,event)

    def execute(self,context):
        rt=pilot_ui._runtime
        try:
            if not rt:
                return {"CANCELLED"}
            rt.transport.require_active()
            context.window_manager.clipboard=json.dumps({
                "protocol":"bc-write-v2","endpoint":rt.transport.endpoint,
                "token":rt.transport.token})
        except Exception:
            return {"CANCELLED"}
        self.report({"INFO"},"Local pairing copied; clear clipboard history after use.")
        return {"FINISHED"}


class BC_K01_PT_tunnel(bpy.types.Panel):
    bl_idname="BC_K01_PT_tunnel"
    bl_label="K01 | Plan-only tunnel test"
    bl_space_type="VIEW_3D"
    bl_region_type="UI"
    bl_category="Connector"

    def draw(self,context):
        self.layout.label(text="No geometry / no remote approval")
        rt=pilot_ui._runtime
        if rt and rt.transport.server:
            self.layout.operator("connector.k01_pair_local")
        else:
            self.layout.label(text="Start the empty pilot first")


pilot_ui.register_candidate()
for cls in (BC_K01_OT_pair_local,BC_K01_PT_tunnel):
    bpy.utils.register_class(cls)
print("K01_TUNNEL_GUI_READY")
