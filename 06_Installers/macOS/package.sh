#!/bin/bash
set -euo pipefail
arch="$1"
case "$arch" in arm64|x86_64) ;; *) exit 2 ;; esac
app="dist/BlenderConnector.app"
probe="dist/BlenderConnectorProbe"
test -d "$app"
test -x "$probe"
lipo -verify_arch "$arch" "$app/Contents/MacOS/BlenderConnector"
lipo -verify_arch "$arch" "$probe"
codesign --verify --deep --strict "$app"
codesign --verify --strict "$probe"
mkdir -p pilot-mac probe-mac/server
ditto "$app" "pilot-mac/BlenderConnector.app"
cp 06_Installers/macOS/PILOT_TR.md pilot-mac/
python - <<'PY'
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
with ZipFile("pilot-mac/BlenderConnector_Addon_v0.0.7.zip","w",ZIP_DEFLATED) as z:
    for p in sorted(Path("04_Blender_Addon/blender_connector").glob("*.py")):
        z.write(p,"blender_connector/"+p.name)
PY
cp -R 02_ChatGPT_Plugin/probe_macos/. probe-mac/
cp -p "$probe" probe-mac/server/BlenderConnectorProbe
test -x probe-mac/server/BlenderConnectorProbe
desktop_zip="BlenderConnector_macOS_Pilot_v0.0.7_${arch}.zip"
probe_zip="BlenderConnectorProbe_macOS_v0.0.3_${arch}.zip"
ditto -c -k --sequesterRsrc pilot-mac "$desktop_zip"
# zip from root preserves the executable bit and plugin manifest layout.
(cd probe-mac && /usr/bin/zip -q -r "../$probe_zip" .)
python - "$probe_zip" <<'PY'
from zipfile import ZipFile
import sys,json,stat
with ZipFile(sys.argv[1]) as z:
    assert z.testzip() is None
    assert (z.getinfo("server/BlenderConnectorProbe").external_attr >> 16) & stat.S_IXUSR
    for p in ("mcp.json",".mcp.json"):
        assert json.loads(z.read(p))["mcpServers"]["blender-probe-macos"]["command"] == "${PLUGIN_ROOT}/server/BlenderConnectorProbe"
PY
shasum -a 256 "$desktop_zip" > "$desktop_zip.sha256"
shasum -a 256 "$probe_zip" > "$probe_zip.sha256"
