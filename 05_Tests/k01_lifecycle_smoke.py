"""Headless Blender real loopback + candidate lifecycle smoke; not GUI acceptance."""
import bpy
import json
import socket
import sys
import time
import uuid
from pathlib import Path

assert bpy.app.background and not bpy.data.filepath
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "04_Blender_Addon"))
from blender_connector import pilot_ui

original = bpy.context.scene
objects = [(o.as_pointer(), o.name) for o in original.objects]


def call(runtime, path, data, token=None):
    transport = runtime.transport
    body = json.dumps(data).encode()
    head = (f"POST /v2/write/{path} HTTP/1.1\r\nHost: {transport.endpoint}\r\n"
            f"Authorization: Bearer {token if token is not None else transport.token}\r\n"
            f"Content-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n").encode()
    with socket.create_connection(("127.0.0.1", int(transport.endpoint.split(":")[1])), timeout=2) as sock:
        sock.sendall(head + body)
        sock.shutdown(socket.SHUT_WR)
        sock.setblocking(False)
        result = bytearray()
        deadline = time.monotonic() + 1.5
        while time.monotonic() < deadline:
            runtime.tick()
            try:
                part = sock.recv(4096)
            except BlockingIOError:
                time.sleep(0.005)
                continue
            if not part:
                break
            result.extend(part)
        header, body = bytes(result).split(b"\r\n\r\n", 1)
        return int(header.split(b" ", 2)[1]), json.loads(body)


pilot_ui.register_candidate()
try:
    for handlers in pilot_ui._handlers():
        assert pilot_ui._revoke_on_event in handlers
    assert bpy.ops.connector.k01_start() == {"FINISHED"}
    rt = pilot_ui._runtime
    assert call(rt, "status", {}, "wrong") == (401, {"error":"unauthorized"})
    code, status = call(rt, "status", {})
    assert code == 200
    op = str(uuid.uuid4())
    plan = dict(status, request_id=op, name="K01_Preview", diameter_mm=100, height_mm=20)
    code, view = call(rt, "plan", plan)
    assert code == 200 and view["state"] == "pending"
    assert rt.pending() == view
    # Direct operator execution with forged hidden fields cannot substitute
    # for the local dialog invocation and preview capture.
    assert bpy.ops.connector.k01_approve(session=status["session_id"], operation=op,
        fingerprint=view["payload_hash"]) == {"CANCELLED"}
    assert rt.pending()["state"] == "pending"
    assert call(rt, "approve", {"operation_id":op})[0] == 404
    assert call(rt, "apply", {"operation_id":op}) == (409, {"error":"apply_not_available"})
    # Trusted local approval entrypoint only; no claim of actual GUI click.
    rt.approve(status["session_id"], op, view["payload_hash"])
    assert call(rt, "operation", {"operation_id":op})[1]["state"] == "approved"
    assert call(rt, "apply", {"operation_id":op}) == (409, {"error":"apply_not_available"})
    # Connection remains available after the independent 60-second approval expires.
    # Advance only the gate clock: this exercises actual TCP without sleeping.
    approved_clock = rt.host.gate._clock
    rt.host.gate._clock = lambda: approved_clock() + 61
    assert call(rt, "operation", {"operation_id":op})[1]["state"] == "expired"
    assert call(rt, "status", {})[0] == 200
    assert rt.transport.server is not None
    assert not len(bpy.context.scene.objects)
    assert [(o.as_pointer(), o.name) for o in original.objects] == objects
    old_token = rt.transport.token
    # Direct handler invocation proves callback effect, not Blender event delivery.
    pilot_ui._revoke_on_event(None)
    assert rt.transport.server is None and rt.host.session is None
    assert bpy.ops.connector.k01_stop() == {"FINISHED"}
    # Immediate restart after stop must create a distinct session and timer.
    assert bpy.ops.connector.k01_start() == {"FINISHED"}
    rt2 = pilot_ui._runtime
    assert rt2 is not rt and rt2.host.session != status["session_id"]
    assert call(rt2, "operation", {"operation_id":op}) == (409, {"error":"unknown_operation"})
    # An old deferred notification cannot stop a fresh runtime.
    pilot_ui._scene_changed(rt)
    assert rt2.transport.server is not None
    assert call(rt2, "status", {}, token=old_token) == (401, {"error":"unauthorized"})
    # Actual scene switch, verified by the runtime poll (not merely callback).
    bpy.context.window.scene = original
    rt2.tick()
    assert rt2.transport.server is None and rt2.host.session is None
    assert [(o.as_pointer(), o.name) for o in original.objects] == objects
    assert bpy.ops.connector.k01_start() == {"FINISHED"}
    rt3 = pilot_ui._runtime
    rt3.host.revoke_local()
    rt3.tick()
    assert rt3.transport.server is None and rt3.transport.token is None
    assert bpy.ops.connector.k01_start() == {"FINISHED"}
    rt4 = pilot_ui._runtime
    rt4.transport.lease_deadline = rt4.transport.clock() - 1
    try:
        rt4.pending()
    except pilot_ui.GateError:
        pass
    else:
        raise AssertionError("Expired lease allowed local action")
    assert rt4.transport.server is None and rt4.host.session is None
    print("K01D_REAL_BLENDER_TCP_LIFECYCLE_OK", bpy.app.version_string)
finally:
    pilot_ui.unregister_candidate()
    assert not bpy.app.timers.is_registered(pilot_ui._tick)
    for handlers in pilot_ui._handlers():
        assert pilot_ui._revoke_on_event not in handlers
