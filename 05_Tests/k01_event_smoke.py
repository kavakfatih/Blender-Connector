"""K01 real Blender save/load event delivery in isolated temp files.

No user data, installation or geometry write. Actual Blender operators, not
manual invocation of handler callbacks. Not a GUI acceptance test.
"""
import bpy
from pathlib import Path
import sys
import tempfile
import uuid
import socket

assert bpy.app.background and not bpy.data.filepath
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"04_Blender_Addon"))
from blender_connector import pilot_ui, _bridge

def assert_stopped(rt, endpoint):
    assert rt.transport.server is None and rt.transport.token is None
    assert rt.host.session is None and rt.host.binding is None
    try:
        sock=socket.create_connection(("127.0.0.1",int(endpoint.split(":")[1])),timeout=0.2)
    except OSError:
        pass
    else:
        sock.close()
        raise AssertionError("Revoked listener still reachable")


def start():
    assert bpy.ops.connector.k01_start()=={"FINISHED"}
    rt=pilot_ui._runtime
    ctx=rt.host.status()
    op=str(uuid.uuid4())
    v=rt.host.plan(dict(ctx,request_id=op,name="K01_Event_Preview",diameter_mm=100,height_mm=20))
    assert v["state"]=="pending"
    rt.approve(ctx["session_id"],op,v["payload_hash"])
    return rt,rt.transport.endpoint


pilot_ui.register_candidate()
try:
    # Start must refuse when the legacy read-only bridge is active.
    _bridge.start()
    try:
        try:
            bpy.ops.connector.k01_start()
        except RuntimeError:
            pass
        else:
            raise AssertionError("K01 start allowed with legacy bridge")
        assert _bridge.running and pilot_ui._runtime.transport.server is None
    finally:
        _bridge.stop()

    with tempfile.TemporaryDirectory(prefix="bc_k01_event_") as directory:
        path=str(Path(directory)/"synthetic.blend")
        rt,endpoint=start()
        assert bpy.ops.wm.save_as_mainfile(filepath=path,copy=True)=={"FINISHED"}
        assert_stopped(rt,endpoint)
        assert not bpy.data.filepath,"Save copy changed active filepath"
        rt,endpoint=start()
        assert bpy.ops.wm.open_mainfile(filepath=path,load_ui=False)=={"FINISHED"}
        assert_stopped(rt,endpoint)
        assert bpy.data.filepath
        # Saved file must be refused even if it contains an empty pilot scene.
        try:
            bpy.ops.connector.k01_start()
        except RuntimeError:
            pass
        else:
            raise AssertionError("Saved file accepted")
        assert pilot_ui._runtime.transport.server is None
    print("K01K_REAL_BLENDER_SAVE_LOAD_EVENTS_OK",bpy.app.version_string)
finally:
    pilot_ui.unregister_candidate()
