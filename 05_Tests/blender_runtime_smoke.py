"""Run inside real headless Blender with --python-exit-code 1."""
import bpy
import importlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "04_Blender_Addon"))
addon = importlib.import_module("blender_connector")
assert bpy.app.version[:2] == (4, 5), bpy.app.version
addon.register()
child = None
try:
    assert bpy.ops.connector.start_bridge() == {"FINISHED"}
    addon._refresh()
    code = """import sys,json
from desktop.blender_client import BlenderSession
s=BlenderSession()
s.pair(sys.stdin.read())
scene=s.read_scene()
print(json.dumps({'scene':scene['scene'],'objects':scene['object_count'],'names':[o['name'] for o in scene['objects']]}))
"""
    env = dict(os.environ, PYTHONPATH=str(root / "09_Connector_Desktop"))
    child = subprocess.Popen([os.environ["CONNECTOR_TEST_PYTHON"], "-c", code],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True, env=env)
    child.stdin.write(json.dumps({"endpoint":addon._bridge.endpoint,"token":addon._bridge.token}))
    child.stdin.close()
    end = time.monotonic() + 10
    while child.poll() is None and time.monotonic() < end:
        addon._refresh()
        time.sleep(0.01)
    if child.poll() is None:
        raise RuntimeError("client timed out")
    assert child.returncode == 0, child.stderr.read()
    result = json.loads(child.stdout.read())
    assert result["objects"] == len(bpy.context.scene.objects)
    assert sorted(result["names"]) == sorted(o.name for o in bpy.context.scene.objects)
    assert bpy.ops.connector.stop_bridge() == {"FINISHED"}
    assert not addon._bridge.running
    print("REAL_BLENDER_SMOKE_OK", bpy.app.version_string, json.dumps(result))
finally:
    if child is not None and child.poll() is None:
        child.kill()
        child.wait()
    addon.unregister()
