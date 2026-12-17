"""Headless actual bpy + real loopback TCP + in-process MCP JSON-RPC contract.

Not stdio/frozen/GUI/normal ChatGPT acceptance. Synthetic factory scene only.
"""
import bpy
import json
import sys
import threading
import time
import uuid
from pathlib import Path
assert bpy.app.background and not bpy.data.filepath
root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root/"04_Blender_Addon"), str(root/"03_MCP_Server")]
from blender_connector.k02_host import K02Host
from blender_connector import write_transport
from k02_candidate import K02Adapter, K02Client

original = bpy.context.scene
original_objects = [(o.as_pointer(), o.name, tuple(o.location)) for o in original.objects]
host = K02Host(bpy)
host.create_local()
transport = write_transport.CandidateTransport(host)
transport.start()
original_response = write_transport.response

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
            a = K02Adapter(K02Client(selected_pairing or pairing))
            a.response(req("initialize", {"protocolVersion":"2025-11-25"}))
            a.response({"jsonrpc":"2.0","method":"notifications/initialized"})
            results.extend(a.response(q) for q in requests)
        except Exception as exc:
            failures.append(type(exc).__name__)
    worker = threading.Thread(target=work)
    worker.start()
    deadline = time.monotonic() + 12
    while worker.is_alive() and time.monotonic() < deadline:
        transport.poll()
        time.sleep(0.005)
    worker.join(timeout=1)
    assert not worker.is_alive() and not failures and len(results) == len(requests), failures
    return results

try:
    pairing = json.dumps({"protocol":"bc-write-v2","endpoint":transport.endpoint,"token":transport.token})
    listing, status = run(req("tools/list"), call("blender_write_status"))
    assert {t["name"] for t in listing["result"]["tools"]} == {
        "blender_write_status","blender_plan_create_cylinder","blender_operation_status","blender_apply_operation"}
    op = str(uuid.uuid4())
    plan = dict(value(status), request_id=op, name="BC_K02_MCP_Cylinder", diameter_mm=100,height_mm=20)
    planned, denied = run(call("blender_plan_create_cylinder", plan),
                          call("blender_apply_operation", {"operation_id":op}))
    assert value(planned)["state"] == "pending"
    assert value(denied, True) == {"error":"approval_required"}
    assert not len(bpy.context.scene.objects)
    host.approve_local(op, host.pending_local()["payload_hash"])
    forged = json.dumps({"protocol":"bc-write-v2","endpoint":transport.endpoint,"token":"x"*43})
    unauthorized, = run(call("blender_apply_operation", {"operation_id":op}), selected_pairing=forged)
    assert value(unauthorized, True) == {"error":"unauthorized"}
    assert not len(bpy.context.scene.objects)
    # Deliberately drop the committed response before writing it to the socket.
    dropped = []
    def lose(status, data):
        if status == 200 and data.get("state") == "applied" and not dropped:
            dropped.append(True)
            raise OSError("synthetic response loss")
        return original_response(status, data)
    write_transport.response = lose
    lost, = run(call("blender_apply_operation", {"operation_id":op}))
    assert value(lost, True) == {"error":"outcome_unknown"}
    assert dropped == [True] and len(bpy.context.scene.objects) == 1
    write_transport.response = original_response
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
    print("K02C_REAL_BLENDER_TCP_MCP_RESPONSE_LOSS_OK", bpy.app.version_string)
finally:
    write_transport.response = original_response
    transport.stop()
