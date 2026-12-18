"""Actual undo/redo operator delivery in factory headless Blender.

The only synthetic edits are scene creation and a world-independent scene
custom property used to populate the undo stack. No mesh/file/network output.
"""
import bpy
import sys
from pathlib import Path
import uuid

assert bpy.app.background and not bpy.data.filepath
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"04_Blender_Addon"))
from blender_connector import pilot_ui


def start():
    assert bpy.ops.connector.k01_start()=={"FINISHED"}
    rt=pilot_ui._runtime
    ctx=rt.host.status()
    op=str(uuid.uuid4())
    plan=rt.host.plan(dict(ctx,request_id=op,name="K01_Undo_Preview",diameter_mm=100,height_mm=20))
    rt.approve(ctx["session_id"],op,plan["payload_hash"])
    return rt


def assert_stopped(rt):
    assert rt.transport.server is None and rt.transport.token is None
    assert rt.host.session is None and rt.host.binding is None


pilot_ui.register_candidate()
try:
    bpy.context.preferences.edit.use_global_undo=True
    assert bpy.ops.ed.undo_push(message="K01 synthetic initial")=={"FINISHED"}
    bpy.context.scene["bc_test_undo"]=1
    assert bpy.ops.ed.undo_push(message="K01 synthetic property")=={"FINISHED"}
    rt=start()
    # No callback or poll invoked manually: only actual Blender operator.
    if bpy.ops.ed.undo.poll():
        assert bpy.ops.ed.undo()=={"FINISHED"}
        assert_stopped(rt)
        print("K01M_REAL_BLENDER_UNDO_OK",bpy.app.version_string)
        rt=start()
        if bpy.ops.ed.redo.poll():
            assert bpy.ops.ed.redo()=={"FINISHED"}
            assert_stopped(rt)
            print("K01M_REAL_BLENDER_REDO_OK",bpy.app.version_string)
        else:
            rt.stop()
            print("K01M_REDO_NOT_AVAILABLE_HEADLESS",bpy.app.version_string)
    else:
        rt.stop()
        print("K01M_UNDO_REDO_NOT_AVAILABLE_HEADLESS",bpy.app.version_string)
finally:
    pilot_ui.unregister_candidate()
