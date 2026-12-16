"""Build candidate plugin ZIP; no account installation."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
root = Path(__file__).resolve().parents[2]
source = root / "02_ChatGPT_Plugin/probe_windows"
exe = root / "dist/BlenderConnectorProbe.exe"
out = root / "BlenderConnectorProbe_Windows_v0.0.3.zip"
assert exe.is_file()
with ZipFile(out,"w",ZIP_DEFLATED) as z:
    for path in ("plugin.json","mcp.json",".mcp.json",".codex-plugin/plugin.json","server/probe.py"):
        z.write(source/path,path)
    z.write(exe,"server/BlenderConnectorProbe.exe")
with ZipFile(out) as z:
    assert z.testzip() is None
    for name in ("mcp.json",".mcp.json"):
        cfg=json.loads(z.read(name))["mcpServers"]["blender-probe-windows"]
        assert cfg["command"]=="${PLUGIN_ROOT}/server/BlenderConnectorProbe.exe"
        assert "server/BlenderConnectorProbe.exe" in z.namelist()
(root/"BlenderConnectorProbe_Windows_v0.0.3.sha256").write_text(hashlib.sha256(out.read_bytes()).hexdigest()+"  "+out.name+"\n",encoding="ascii")
