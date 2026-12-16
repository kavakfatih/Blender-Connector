"""Run inside real headless Blender with --python-exit-code 1."""
import argparse
import bpy
import importlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--expect-version", default="4.5", metavar="MAJOR.MINOR")
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
assert bpy.app.background and not bpy.data.filepath, "Use a fresh headless factory scene"
assert ".".join(map(str, bpy.app.version[:2])) == args.expect_version, bpy.app.version
sys.path.insert(0, str(root / "04_Blender_Addon"))
addon = importlib.import_module("blender_connector")
addon.register()
child = None
try:
    assert bpy.ops.connector.start_bridge() == {"FINISHED"}
    addon._refresh()
    code = """import json
import sys
from desktop.blender_client import BlenderSession
from mcp_test_support import call, data, run

pairing = sys.stdin.read()
session = BlenderSession()
session.pair(pairing)
scene = session.read_scene()
response, = run(call("blender_scene_info"), pairing=pairing)
assert response["result"]["isError"] is False
summary = {key: scene[key] for key in ("scene", "object_count", "objects_truncated", "units")}
summary["objects"] = [{key: obj[key] for key in ("name", "type", "dimensions_bu")}
                      for obj in scene["objects"]]
assert data(response) == {"status": "ok", "data": summary}
print(json.dumps({"scene": scene["scene"], "objects": scene["object_count"],
                  "names": [obj["name"] for obj in scene["objects"]]}))
"""
    env = dict(os.environ, PYTHONPATH=os.pathsep.join(
        str(root / folder) for folder in ("09_Connector_Desktop", "05_Tests")))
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
    print("REAL_BLENDER_MCP_SCENE_OK")
finally:
    if child is not None and child.poll() is None:
        child.kill()
        child.wait()
    addon.unregister()
