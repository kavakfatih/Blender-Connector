"""Explicit local GUI acceptance harness; launch only a fresh factory Blender.

No installation, clipboard, tunnel, external service, remote approval or geometry.
The worker performs only fixed typed loopback requests. All bpy access stays
on Blender's main thread. Never run in a production Blender instance.
"""
import bpy
import json
from pathlib import Path
import queue
import sys
import threading

if bpy.app.background or bpy.data.filepath or "--factory-startup" not in sys.argv:
    raise RuntimeError("Use a separate unsaved factory Blender GUI process")
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"04_Blender_Addon"))
sys.path.insert(0,str(root/"03_MCP_Server"))
sys.path.insert(0,str(root/"05_Tests"))
from blender_connector import pilot_ui
from write_client import WriteClient, ClientError
from k01_gui_state import PlanIdentity

_job=None
_identity=PlanIdentity()
_message="Start the empty pilot using the security panel above."


def _worker(raw,action,operation,out):
    # No bpy, runtime reference or local approval call here.
    try:
        c=WriteClient(raw)
        if action=="plan":
            args=dict(c.status(),request_id=operation,name="K01_GUI_Preview",
                      diameter_mm=100,height_mm=20)
            value=c.plan(args)
        else:
            value=c.operation(operation)
        out.put(("ok",value["state"]))
    except ClientError as exc:
        out.put(("error",str(exc)))
    except Exception:
        out.put(("error","unavailable"))


def _redraw():
    for w in bpy.context.window_manager.windows:
        for area in w.screen.areas:
            if area.type=="VIEW_3D":
                area.tag_redraw()


def _poll():
    global _job,_message
    if _job is None:
        return None
    runtime,action,operation,out,worker=_job
    try:
        kind,state=out.get_nowait()
    except queue.Empty:
        if worker.is_alive():
            return 0.1
        kind,state="error","unavailable"
    _job=None
    if runtime is not pilot_ui._runtime or not runtime.transport.server:
        _message="Session stopped; result discarded."
    elif kind!="ok":
        _message="Test refused: "+state
    elif action=="plan" and state=="pending":
        _message="PENDING: review or cancel approval."
    elif action=="check" and state=="approved":
        _message="APPROVED: no geometry created."
    else:
        _message="Observed state: "+state
    _redraw()
    return None


def _start(action):
    global _job,_message
    if _job is not None:
        return False
    rt=pilot_ui._runtime
    if not rt or not rt.transport.server:
        return False
    try:
        rt.transport.require_active()
    except Exception:
        return False
    # Explicit repeated clicks replay the same fixed plan ID, even after an
    # ambiguous response. A fresh pilot is required for a fresh plan.
    operation = _identity.for_plan(rt) if action=="plan" else _identity.for_check(rt)
    if operation is None:
        return False
    raw=json.dumps({"protocol":"bc-write-v2","endpoint":rt.transport.endpoint,
                    "token":rt.transport.token})
    out=queue.Queue(maxsize=1)
    worker=threading.Thread(target=_worker,args=(raw,action,operation,out),daemon=True)
    _job=(rt,action,operation,out,worker)
    _message="Testing local loopback..."
    worker.start()
    bpy.app.timers.register(_poll,first_interval=0.1,persistent=False)
    return True


class BC_K01_OT_gui_plan(bpy.types.Operator):
    bl_idname="connector.k01_gui_plan"
    bl_label="1. Create / replay fixed test plan"
    def execute(self,context):
        return {"FINISHED"} if _start("plan") else {"CANCELLED"}


class BC_K01_OT_gui_check(bpy.types.Operator):
    bl_idname="connector.k01_gui_check"
    bl_label="3. Check approval via loopback"
    def execute(self,context):
        return {"FINISHED"} if _start("check") else {"CANCELLED"}


class BC_K01_PT_gui_acceptance(bpy.types.Panel):
    bl_idname="BC_K01_PT_gui_acceptance"
    bl_label="K01 | Local GUI acceptance"
    bl_space_type="VIEW_3D"
    bl_region_type="UI"
    bl_category="Connector"
    def draw(self,context):
        layout=self.layout
        layout.label(text="Fixed synthetic test | no geometry")
        rt=pilot_ui._runtime
        if not rt or not rt.transport.server:
            layout.label(text="Stopped / start a new pilot")
            return
        col=layout.column()
        col.enabled=_job is None
        col.operator("connector.k01_gui_plan")
        col.label(text="2. Approve in K01 security panel")
        col.operator("connector.k01_gui_check")
        layout.label(text=_message if _identity.runtime is rt else "New session; create a plan.")


pilot_ui.register_candidate()
for cls in (BC_K01_OT_gui_plan,BC_K01_OT_gui_check,BC_K01_PT_gui_acceptance):
    bpy.utils.register_class(cls)
print("K01_GUI_HARNESS_READY: start pilot manually in Connector sidebar")
