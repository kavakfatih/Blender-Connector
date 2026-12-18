"""Actual headless K04 lifecycle + external source/frozen MCP over distinct v4 protocol."""
import bpy
import json
import os
import subprocess
import sys
sys.dont_write_bytecode = True
import threading
import time
import uuid
from pathlib import Path
assert bpy.app.background and not bpy.data.filepath
root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/"04_Blender_Addon"), str(root/"03_MCP_Server")]
from blender_connector import k04_ui as ui, k04_transport

original = bpy.context.scene
original_objects = [(o.as_pointer(), o.name, tuple(o.location)) for o in original.objects]
ui.register_candidate()
rt = ui.start_local()
host = rt.host
transport = rt.transport
original_response = k04_transport.response

def req(method, params=None):
    return {"jsonrpc":"2.0","id":1,"method":method,"params":params or {}}

def call(name, args=None):
    return req("tools/call", {"name":name,"arguments":args or {}})

def value(reply, failed=False):
    assert reply["result"]["isError"] is failed, reply
    return json.loads(reply["result"]["content"][0]["text"])

def run(*requests, selected_pairing=None):
    results = []
    failures = []
    def work():
        try:
            env = dict(os.environ)
            for key in ("CONTROL_PLANE_API_KEY","OPENAI_API_KEY","BLENDER_CONNECTOR_PAIRING",
                        "BLENDER_CONNECTOR_TUNNEL_REINIT","BLENDER_CONNECTOR_K00_WRITE",
                        "BLENDER_CONNECTOR_K01_PLAN","BLENDER_CONNECTOR_K01_PAIRING","BLENDER_CONNECTOR_K04_PAIRING"):
                env.pop(key,None)
            env.pop("BC_K03_TEST_PAIRING",None)
            env["BLENDER_CONNECTOR_K04_APPLY"]="1"
            env["BLENDER_CONNECTOR_K04_PAIRING"] = selected_pairing or pairing
            exe = env.get("BC_TEST_K04_EXE")
            command = [exe] if exe else [env["BC_TEST_PYTHON"], str(root/"03_MCP_Server/k04_adapter.py")]
            msgs = [req("initialize", {"protocolVersion":"2025-11-25"}),
                    {"jsonrpc":"2.0","method":"notifications/initialized"},*requests]
            proc = subprocess.run(command,input="".join(json.dumps(q)+"\n" for q in msgs),
                                  text=True,capture_output=True,env=env,timeout=30)
            assert proc.returncode == 0 and not proc.stderr
            assert transport_token not in proc.stdout
            replies = [json.loads(line) for line in proc.stdout.splitlines()]
            assert replies[0]["result"]["serverInfo"]["version"] == "0.0.14-k04-candidate"
            results.extend(replies[1:])
        except Exception as exc:
            failures.append(type(exc).__name__)
    worker = threading.Thread(target=work)
    worker.start()
    deadline = time.monotonic() + 32
    while worker.is_alive() and time.monotonic() < deadline:
        transport.poll()
        time.sleep(0.005)
    worker.join(timeout=1)
    assert not worker.is_alive() and not failures and len(results) == len(requests), failures
    return results

try:
    transport_token = transport.token
    pairing = json.dumps({"protocol":"bc-write-v4","endpoint":transport.endpoint,"token":transport.token})
    listing, status = run(req("tools/list"), call("blender_write_status"))
    assert {t["name"] for t in listing["result"]["tools"]} == {
        "blender_write_status","blender_plan_create_cylinder","blender_operation_status","blender_apply_operation"}
    # A genuine old v2 client with the same ephemeral token cannot access v4.
    from write_client import WriteClient, ClientError
    old = WriteClient(pairing.replace("bc-write-v4","bc-write-v2"))
    rejected = []
    def legacy():
        try:
            old.status()
        except ClientError as exc:
            rejected.append(str(exc))
    worker = threading.Thread(target=legacy)
    worker.start()
    limit = time.monotonic()+4
    while worker.is_alive() and time.monotonic()<limit:
        transport.poll()
        time.sleep(0.005)
    worker.join(timeout=1)
    assert rejected==["incompatible_bridge"] and not worker.is_alive()
    op = str(uuid.uuid4())
    plan = dict(value(status), request_id=op, name="BC_K02_MCP_Cylinder", diameter_mm=100,height_mm=20)
    planned, denied = run(call("blender_plan_create_cylinder", plan),
                          call("blender_apply_operation", {"operation_id":op}))
    assert value(planned)["state"] == "pending"
    assert value(denied, True) == {"error":"approval_required"}
    assert not len(bpy.context.scene.objects)
    current=rt.pending()
    rt.approve_preview(host.session,op,current["payload_hash"],current["preview"])
    forged = json.dumps({"protocol":"bc-write-v4","endpoint":transport.endpoint,"token":"x"*43})
    unauthorized, = run(call("blender_apply_operation", {"operation_id":op}), selected_pairing=forged)
    assert value(unauthorized, True) == {"error":"unauthorized"}
    assert not len(bpy.context.scene.objects)
    # Deliberately drop the committed response before writing it to the socket.
    dropped = []
    def lose(status, data, protocol):
        if status == 200 and data.get("state") == "applied" and not dropped:
            dropped.append(True)
            raise OSError("synthetic response loss")
        return original_response(status, data, protocol)
    k04_transport.response = lose
    lost, = run(call("blender_apply_operation", {"operation_id":op}))
    assert value(lost, True) == {"error":"outcome_unknown"}
    assert dropped == [True] and len(bpy.context.scene.objects) == 1
    k04_transport.response = original_response
    observed, replay = run(call("blender_operation_status", {"operation_id":op}),
                           call("blender_apply_operation", {"operation_id":op}))
    v = value(observed)
    assert v == value(replay) and v["state"] == "applied"
    assert v["result"]["measured_mm"] == [100,100,20] and "payload_hash" not in v
    assert len(bpy.context.scene.objects) == 1
    assert [(o.as_pointer(),o.name,tuple(o.location)) for o in original.objects] == original_objects
    transport.stop()
    stopped, = run(call("blender_apply_operation", {"operation_id":op}))
    assert value(stopped, True) == {"error":"outcome_unknown"}
    assert len(bpy.context.scene.objects) == 1
    print("K04C_REAL_BLENDER_STDIO_V4_OK", bpy.app.version_string)
finally:
    k04_transport.response = original_response
    ui.unregister_candidate()
