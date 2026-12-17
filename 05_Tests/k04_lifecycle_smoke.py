"""Actual headless Blender K04 UI registration/lifecycle, not human GUI proof."""
import bpy
import socket
import sys
sys.dont_write_bytecode = True
import tempfile
import uuid
from pathlib import Path
assert bpy.app.background and not bpy.data.filepath
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"04_Blender_Addon"))
from blender_connector import k04_ui as ui, _bridge
from blender_connector.write_gate import GateError

original = bpy.context.scene
baseline = [(o.as_pointer(),o.name,tuple(o.location)) for o in original.objects]

def denied(code, fn):
    try:
        fn()
    except GateError as exc:
        assert str(exc) == code, (str(exc),code)
    else:
        raise AssertionError("expected " + code)

def closed(rt, endpoint):
    assert not rt.transport.server and rt.transport.token is None and rt.host.session is None
    try:
        with socket.create_connection(("127.0.0.1",int(endpoint.split(":")[1])),timeout=0.2):
            raise AssertionError("revoked listener reachable")
    except OSError:
        pass

def plan(rt, name):
    ctx = rt.host.status()
    op = str(uuid.uuid4())
    p = rt.host.plan(dict(ctx,request_id=op,name=name,diameter_mm=100,height_mm=20))
    return ctx,op,p

def approve(rt, ctx, op, p):
    return rt.approve_preview(ctx["session_id"],op,p["payload_hash"],p["preview"])

ui.register_candidate()
try:
    assert bpy.ops.connector.k04_start()=={"CANCELLED"}
    _bridge.start()
    try:
        try:
            ui.start_local()
        except RuntimeError:
            pass
        else:
            raise AssertionError("legacy bridge active")
        assert _bridge.running
    finally:
        _bridge.stop()
    rt = ui.start_local()
    endpoint = rt.transport.endpoint
    assert bpy.context.scene.name.startswith("BC_K04_Pilot")
    ctx,op,p = plan(rt,"K04_Lifecycle_Cylinder")
    assert bpy.ops.connector.k04_approve(session=ctx["session_id"],operation=op,
                fingerprint=p["payload_hash"])=={"CANCELLED"}
    denied("approval_required",lambda:rt.host.apply(op))
    denied("conflict",lambda:rt.approve_preview(ctx["session_id"],op,p["payload_hash"],
                dict(p["preview"],height_mm=21)))
    assert rt.pending()["state"]=="pending"
    approve(rt,ctx,op,p)
    applied = rt.host.apply(op)
    assert applied["state"]=="applied" and rt.host.result_local()["measured_mm"]==[100,100,20]
    assert len(bpy.context.scene.objects)==1
    assert rt.host.apply(op)==applied
    assert bpy.ops.connector.k04_stop()=={"FINISHED"}
    closed(rt,endpoint)
    assert len(bpy.context.scene.objects)==1
    assert [(o.as_pointer(),o.name,tuple(o.location)) for o in original.objects]==baseline

    # K05: revoke an approved but not yet applied operation explicitly.
    rt=ui.start_local()
    endpoint=rt.transport.endpoint
    ctx,op,p=plan(rt,"K05_RevokedBeforeApply")
    approve(rt,ctx,op,p)
    pilot=bpy.context.scene
    assert len(pilot.objects)==0
    assert bpy.ops.connector.k04_stop()=={"FINISHED"}
    closed(rt,endpoint)
    denied("write_disabled",lambda:rt.host.apply(op))
    assert len(pilot.objects)==0
    assert [(o.as_pointer(),o.name,tuple(o.location)) for o in original.objects]==baseline
    print("K05_REVOKE_BEFORE_APPLY_OK",bpy.app.version_string)

    rt=ui.start_local()
    endpoint=rt.transport.endpoint
    ctx,op,p=plan(rt,"K04_Switch")
    approve(rt,ctx,op,p)
    bpy.context.window.scene=original
    rt.tick()
    closed(rt,endpoint)
    denied("write_disabled",lambda:rt.host.apply(op))

    with tempfile.TemporaryDirectory(prefix="bc_k04_event_") as directory:
        path=str(Path(directory)/"synthetic.blend")
        rt=ui.start_local()
        endpoint=rt.transport.endpoint
        ctx,op,p=plan(rt,"K04_Save")
        approve(rt,ctx,op,p)
        assert bpy.ops.wm.save_as_mainfile(filepath=path,copy=True)=={"FINISHED"}
        closed(rt,endpoint)
        assert not bpy.data.filepath
        rt=ui.start_local()
        endpoint=rt.transport.endpoint
        assert bpy.ops.wm.open_mainfile(filepath=path,load_ui=False)=={"FINISHED"}
        closed(rt,endpoint)
        assert not ui._launch_valid
        try:
            ui.start_local()
        except (RuntimeError,GateError):
            pass
        else:
            raise AssertionError("loaded file accepted")
    print("K04A_REAL_BLENDER_LIFECYCLE_OK",bpy.app.version_string)
finally:
    ui.unregister_candidate()
    assert not bpy.app.timers.is_registered(ui._tick)
    assert ui._revoke_on_load not in bpy.app.handlers.load_pre
    for handlers in ui._handlers():
        assert ui._revoke_on_event not in handlers
