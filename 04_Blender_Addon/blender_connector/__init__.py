"""Blender 4.5 diagnostic add-on. Explicit local start; no scene mutations."""
bl_info = {
    "name": "Blender Connector",
    "author": "Blender Connector project",
    "version": (0, 0, 7),
    "blender": (4, 5, 0),
    "location": "View3D > Sidebar > Connector",
    "description": "Read-only local scene snapshot bridge",
    "category": "System",
}

import bpy
import time
from bpy.app.handlers import persistent
from .bridge import Bridge
from .snapshot import build_snapshot

_bridge = Bridge()
_last_error = False
_last_snapshot = 0.0

def _refresh():
    global _last_error, _last_snapshot
    if not _bridge.running:
        return None
    now = time.monotonic()
    if now - _last_snapshot >= 1.0:
        try:
            _bridge.publish(build_snapshot(bpy))
            _last_error = False
        except Exception:
            _bridge.invalidate()
            _last_error = True
        _last_snapshot = now
    _bridge.poll()
    return 0.05 if _bridge.running else None

def _stop():
    global _last_snapshot
    _last_snapshot = 0.0
    if bpy.app.timers.is_registered(_refresh):
        bpy.app.timers.unregister(_refresh)
    _bridge.stop()

class CONNECTOR_OT_start(bpy.types.Operator):
    bl_idname = "connector.start_bridge"
    bl_label = "Start read-only bridge"
    def execute(self, context):
        if _bridge.running:
            self.report({"WARNING"}, "Bridge already running")
            return {"CANCELLED"}
        try:
            _bridge.start()
            bpy.app.timers.register(_refresh, first_interval=0.0, persistent=False)
        except (OSError, RuntimeError, ValueError):
            _stop()
            self.report({"ERROR"}, "Bridge start failed")
            return {"CANCELLED"}
        return {"FINISHED"}

class CONNECTOR_OT_stop(bpy.types.Operator):
    bl_idname = "connector.stop_bridge"
    bl_label = "Stop bridge"
    def execute(self, context):
        _stop()
        return {"FINISHED"}

class CONNECTOR_OT_copy_pairing(bpy.types.Operator):
    bl_idname = "connector.copy_pairing"
    bl_label = "Copy local pairing details"
    def execute(self, context):
        import json
        if not _bridge.running:
            return {"CANCELLED"}
        context.window_manager.clipboard = json.dumps({
            "endpoint": _bridge.endpoint, "token": _bridge.token})
        self.report({"INFO"}, "Pairing copied. Use only in local Connector; do not share.")
        return {"FINISHED"}

class CONNECTOR_PT_panel(bpy.types.Panel):
    bl_label = "Blender Connector"
    bl_idname = "CONNECTOR_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Connector"
    def draw(self, context):
        layout = self.layout
        layout.label(text="Read-only | v0.0.7")
        layout.label(text="Running" if _bridge.running else "Stopped")
        if _bridge.running:
            layout.label(text=_bridge.endpoint)
            if _last_error:
                layout.label(text="Snapshot unavailable", icon="ERROR")
            layout.operator("connector.copy_pairing")
            layout.operator("connector.stop_bridge")
        else:
            layout.operator("connector.start_bridge")

_CLASSES = (CONNECTOR_OT_start, CONNECTOR_OT_stop,
            CONNECTOR_OT_copy_pairing, CONNECTOR_PT_panel)

def register():
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.app.handlers.load_pre.append(_before_load)

@persistent
def _before_load(_):
    _stop()

def unregister():
    _stop()
    if _before_load in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(_before_load)
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
