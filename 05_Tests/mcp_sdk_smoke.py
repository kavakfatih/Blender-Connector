"""Independent MCP Python SDK checks. Run in a fresh Python process only."""
import argparse
import asyncio
import json
import platform
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "02_ChatGPT_Plugin/probe_windows/server/probe.py"
ADAPTER = ROOT / "03_MCP_Server/server.py"
PING = "connector_ping"
STATUS = "blender_connection_status"
SCENE = "blender_scene_info"


@asynccontextmanager
async def connect(command, args, cwd, *, probe=False, env=None):
    params = StdioServerParameters(command=str(command), args=args, cwd=cwd, env=env)
    async with stdio_client(params) as streams, ClientSession(*streams) as session:
        hello = await session.initialize()
        assert hello.protocolVersion == "2025-11-25"
        assert hello.capabilities.tools is not None
        assert hello.serverInfo.name == ("blender-connector-probe-windows" if probe else "blender-connector-dev")
        tools = (await session.list_tools()).tools
        expected = [PING] if probe else [PING, STATUS, SCENE]
        assert sorted(t.name for t in tools) == sorted(expected)
        assert all(t.annotations.readOnlyHint and not t.annotations.openWorldHint for t in tools)
        ping = await call(session, PING, {"challenge": "BC-SDK"})
        assert ping["challenge"] == "BC-SDK" and ping["runtime_os"] == platform.system()
        if probe:
            assert ping["probe_version"] == "0.0.3" and ping["blender_connected"] is False
        print("SDK_DISCOVERY_OK", hello.serverInfo.name, hello.serverInfo.version, len(tools))
        yield session


async def call(session, name, arguments=None, expected="ok"):
    result = await session.call_tool(name, arguments or {})
    assert result.isError == (expected != "ok")
    assert len(result.content) == 1 and result.content[0].type == "text"
    data = json.loads(result.content[0].text)
    assert data["status"] == expected
    return data


async def blender_check():
    import bpy

    assert bpy.app.background and bpy.app.version[:2] == (4, 5) and not bpy.data.filepath
    sys.path.insert(0, str(ROOT / "04_Blender_Addon"))
    import blender_connector as addon

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.name = "Synthetic"
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.ops.mesh.primitive_cube_add(size=2)
    bpy.context.object.name = "Küp"
    bpy.context.object.dimensions = (1, 2, 3)
    bpy.context.view_layer.update()

    async def pump():
        # Run timers on the bpy thread while awaiting SDK stdio responses.
        while True:
            addon._refresh()
            await asyncio.sleep(0.01)

    addon.register()
    task = asyncio.create_task(pump())
    try:
        assert bpy.ops.connector.start_bridge() == {"FINISHED"}
        bridge = addon._bridge
        original = bridge.token
        pairing = json.dumps({"endpoint": bridge.endpoint, "token": original})
        async with connect(sys.executable, [str(ADAPTER)], ROOT,
                           env={"BLENDER_CONNECTOR_PAIRING": pairing}) as session:
            assert (await call(session, STATUS))["snapshot_ready"]
            scene = (await call(session, SCENE))["data"]
            assert scene == {
                "scene": "Synthetic", "object_count": 1, "objects_truncated": False,
                "units": {"system": "METRIC", "scale_length": 1.0},
                "objects": [{"name": "Küp", "type": "MESH", "dimensions_bu": [1, 2, 3]}],
            }
            assert bpy.ops.connector.stop_bridge() == {"FINISHED"}
            await call(session, SCENE, expected="unavailable")
            assert bpy.ops.connector.start_bridge() == {"FINISHED"}
            assert bridge.token != original
            await call(session, SCENE, expected="unavailable")
            bpy.ops.wm.read_factory_settings(use_empty=True)
            assert not bridge.running and bridge.token is None
        print("SDK_BLENDER_OK", bpy.app.version_string, "scene, stop, rotation, load")
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        addon.unregister()


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--blender", action="store_true")
    parser.add_argument("--windows-package", type=Path)
    options = parser.parse_args()
    if options.windows_package:
        assert platform.system() == "Windows"
        plugin = options.windows_package.resolve()
        config = json.loads((plugin / "mcp.json").read_text(encoding="utf-8"))
        server = config["mcpServers"]["blender-probe-windows"]
        assert server == {"type": "stdio", "command": "./server/BlenderConnectorProbe.exe",
                          "args": [], "cwd": "${PLUGIN_ROOT}"}
        exe = plugin / server["command"]
        assert exe.is_file() and exe.resolve().is_relative_to(plugin)
        async with connect(exe, [], plugin, probe=True):
            pass
    else:
        async with connect(sys.executable, [str(PROBE)], ROOT, probe=True):
            pass
    async with connect(sys.executable, [str(ADAPTER)], ROOT) as session:
        await call(session, SCENE, expected="not_paired")
    if options.blender:
        await blender_check()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    asyncio.run(asyncio.wait_for(main(), timeout=60))
