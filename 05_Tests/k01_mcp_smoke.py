"""Real headless Blender + stdio MCP subprocess + loopback HTTP v2.

No geometry, user files, tunnel, or GUI approval claims.
"""
import bpy
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import uuid

assert bpy.app.background and not bpy.data.filepath
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/"04_Blender_Addon"))
from blender_connector import pilot_ui
from blender_connector.bridge import Bridge

original=bpy.context.scene
objects=[(o.as_pointer(),o.name) for o in original.objects]


def call(name,args=None):
    return {"jsonrpc":"2.0","id":3,"method":"tools/call",
            "params":{"name":name,"arguments":args or {}}}


def run(endpoint,token,poll,*calls,enabled=True):
    env=dict(os.environ)
    for k in ("BLENDER_CONNECTOR_K01_PLAN","BLENDER_CONNECTOR_K01_PAIRING",
              "BLENDER_CONNECTOR_TUNNEL_REINIT","CONTROL_PLANE_API_KEY","OPENAI_API_KEY"):
        env.pop(k,None)
    if enabled:
        env["BLENDER_CONNECTOR_K01_PLAN"]="1"
    env["BLENDER_CONNECTOR_K01_PAIRING"]=json.dumps(
        {"protocol":"bc-write-v2","endpoint":endpoint,"token":token})
    messages=[{"jsonrpc":"2.0","id":1,"method":"initialize",
               "params":{"protocolVersion":"2025-11-25"}},
              {"jsonrpc":"2.0","method":"notifications/initialized"},*calls]
    inbox=[]
    def child():
        try:
            inbox.append(subprocess.run(
                [os.environ["BC_TEST_K01_EXE"]] if os.environ.get("BC_TEST_K01_EXE") else
                [os.environ["BC_TEST_PYTHON"],str(root/"03_MCP_Server/write_adapter.py")],
                input="".join(json.dumps(m)+"\n" for m in messages),
                text=True,capture_output=True,env=env,timeout=30,check=False))
        except Exception:
            inbox.append(None)
    worker=threading.Thread(target=child)
    worker.start()
    deadline=time.monotonic()+32
    while worker.is_alive() and time.monotonic()<deadline:
        poll()
        time.sleep(0.005)
    worker.join(timeout=1)
    assert not worker.is_alive() and inbox and inbox[0] is not None,"MCP child timeout"
    proc=inbox[0]
    assert proc.returncode==0 and not proc.stderr,"MCP child failed"
    assert token not in proc.stdout,"Token leak"
    replies=[json.loads(line) for line in proc.stdout.splitlines()]
    assert replies[0]["result"]["serverInfo"]["version"]=="0.0.12-k01"
    assert len(replies)==1+len(calls)
    return replies[1:]


def value(reply,failed=False):
    result=reply["result"]
    assert result["isError"] is failed
    return json.loads(result["content"][0]["text"])


pilot_ui.register_candidate()
try:
    assert bpy.ops.connector.k01_start()=={"FINISHED"}
    rt=pilot_ui._runtime
    endpoint,token=rt.transport.endpoint,rt.transport.token
    def requests(*calls,**kwargs):
        return run(endpoint,token,rt.tick,*calls,**kwargs)
    disabled,=requests(call("blender_write_status"),enabled=False)
    assert value(disabled,True)=={"error":"write_disabled"}
    status,=requests(call("blender_write_status"))
    context=value(status)
    op=str(uuid.uuid4())
    plan=dict(context,request_id=op,name="K01_MCP_Preview",diameter_mm=100,height_mm=20)
    planned,replay,conflict,wrong= requests(
        call("blender_plan_create_cylinder",plan),
        call("blender_plan_create_cylinder",plan),
        call("blender_plan_create_cylinder",dict(plan,height_mm=21)),
        call("blender_plan_create_cylinder",dict(plan,scene_id=str(uuid.uuid4()))))
    preview=value(planned)
    assert preview["state"]=="pending" and preview["operation_id"]==op
    assert "payload_hash" not in preview and value(replay)==preview
    assert value(conflict,True)=={"error":"conflict"}
    assert value(wrong,True)=={"error":"wrong_scene"}
    observed,apply,approve=requests(call("blender_operation_status",{"operation_id":op}),
        call("blender_apply_operation",{"operation_id":op}),
        call("blender_approve",{"operation_id":op}))
    assert value(observed)==preview
    assert apply["error"]["code"]==-32602 and approve["error"]["code"]==-32602
    # Local host entrypoint, not an actual GUI button click.
    rt.approve(context["session_id"],op,rt.pending()["payload_hash"])
    approved,=requests(call("blender_operation_status",{"operation_id":op}))
    assert value(approved)["state"]=="approved"
    assert not len(bpy.context.scene.objects)
    assert [(o.as_pointer(),o.name) for o in original.objects]==objects
    assert bpy.ops.connector.k01_stop()=={"FINISHED"}
    stopped,=run(endpoint,token,lambda:None,call("blender_write_status"))
    assert value(stopped,True)=={"error":"unavailable"}

    # Genuine old bridge: even falsely labelled v2 pairing must fail.
    legacy=Bridge()
    legacy.start()
    try:
        legacy_status,legacy_plan=run(legacy.endpoint.removeprefix("http://"),legacy.token,
            legacy.poll,call("blender_write_status"),call("blender_plan_create_cylinder",plan))
        assert value(legacy_status,True)["error"] in ("incompatible_bridge","unavailable")
        assert value(legacy_plan,True)["error"] in ("incompatible_bridge","unavailable")
        assert legacy.running
    finally:
        legacy.stop()
    assert [(o.as_pointer(),o.name) for o in original.objects]==objects
    print("K01H_REAL_BLENDER_MCP_V2_OK",bpy.app.version_string)
finally:
    pilot_ui.unregister_candidate()
