"""Real Blender K01b candidate smoke; run manually in factory headless Blender.

Not a GUI or live MCP acceptance. No geometry mutation or file write.
"""
import bpy
import json
import sys
import uuid
from pathlib import Path

assert bpy.app.background and not bpy.data.filepath
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "04_Blender_Addon"))
from blender_connector.pilot_host import PilotHost
from blender_connector.write_http import dispatch

original = bpy.context.scene
original_objects = [(o.as_pointer(), o.name) for o in original.objects]
host = PilotHost(bpy)
def call(path, data, token="test-token"):
    body = json.dumps(data).encode()
    head = (f"POST /v2/write/{path} HTTP/1.1\r\nHost: 127.0.0.1:1234\r\n"
            f"Authorization: Bearer {token}\r\nContent-Type: application/json\r\n"
            f"Content-Length: {len(body)}\r\n\r\n").encode()
    return dispatch(head + body, "127.0.0.1:1234", "test-token", host)

assert call("status", {}) == (409, {"error":"write_disabled"})
host.create_local()
code, status = call("status", {})
assert code == 200
op = str(uuid.uuid4())
plan = dict(status, request_id=op, name="Cylinder", diameter_mm=100, height_mm=20)
code, result = call("plan", plan)
assert code == 200 and result["state"] == "pending"
assert call("apply", {"operation_id":op}) == (409, {"error":"apply_not_available"})
host.approve_local(op, result["payload_hash"])
assert call("operation", {"operation_id":op})[1]["state"] == "approved"
assert call("apply", {"operation_id":op}) == (409, {"error":"apply_not_available"})
assert not len(bpy.context.scene.objects)
assert [(o.as_pointer(), o.name) for o in original.objects] == original_objects
bpy.context.window.scene = original
assert call("status", {}) == (409, {"error":"wrong_scene"})
assert call("status", {}) == (409, {"error":"write_disabled"})
print("K01B_REAL_BLENDER_HOST_SMOKE_OK", bpy.app.version_string)
