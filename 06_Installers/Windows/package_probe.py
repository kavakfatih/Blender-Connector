"""Package one frozen binary for standalone and local catalog diagnostics."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "02_ChatGPT_Plugin/probe_windows"
EXE = "server/BlenderConnectorProbe.exe"
PLUGIN = "blender-connector-probe-windows"
PREFIX = "plugins/" + PLUGIN + "/"
CATALOG = ".agents/plugins/marketplace.json"
FILES = ("plugin.json", "mcp.json", ".mcp.json", ".codex-plugin/plugin.json", "server/probe.py")


def validate(source):
    def read(name):
        return json.loads((source / name).read_text(encoding="utf-8"))

    manifest = read("plugin.json")
    legacy = read(".codex-plugin/plugin.json")
    for doc in (manifest, legacy):
        if doc["name"] != PLUGIN or doc["version"] != "0.0.3":
            raise ValueError("Unexpected probe identity")
    if legacy["mcpServers"] != "./.mcp.json":
        raise ValueError("Invalid MCP config reference")
    expected = {"blender-probe-windows": {
        "type": "stdio", "command": "./" + EXE, "args": [], "cwd": "${PLUGIN_ROOT}"}}
    for name in ("mcp.json", ".mcp.json"):
        if read(name)["mcpServers"] != expected:
            raise ValueError("Unexpected Windows launcher")


def package(source, exe, output, *, catalog=False):
    validate(source)
    prefix = PREFIX if catalog else ""
    name = "BlenderConnectorProbe_Windows" + ("_Local" if catalog else "") + "_v0.0.3"
    archive = output / (name + ".zip")
    with ZipFile(archive, "w", ZIP_DEFLATED) as z:
        if catalog:
            market = {
                "name": "blender-connector-windows",
                "interface": {"displayName": "Blender Connector Windows"},
                "plugins": [{
                    "name": PLUGIN,
                    "source": {"source": "local", "path": "./" + prefix.rstrip("/")},
                    "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                    "category": "Productivity",
                }],
            }
            z.writestr(CATALOG, json.dumps(market, indent=2))
        for path in FILES:
            z.write(source / path, prefix + path)
        z.write(exe, prefix + EXE)
    with ZipFile(archive) as z:
        if z.testzip() is not None or z.read(prefix + EXE) != exe.read_bytes():
            raise ValueError("Package verification failed")
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix(".sha256").write_text(digest + "  " + archive.name + "\n", encoding="ascii")
    return archive


if __name__ == "__main__":
    for local in (False, True):
        package(SOURCE, ROOT / "dist" / Path(EXE).name, ROOT, catalog=local)
