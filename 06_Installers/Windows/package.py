"""Bundle portable app and installable add-on. Run after frozen build."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import shutil

root = Path(__file__).resolve().parents[2]
out = root / "pilot"
out.mkdir(exist_ok=True)
app = root / "dist/BlenderConnector"
assert (app / "BlenderConnector.exe").is_file()
addon = root / "04_Blender_Addon/blender_connector"
with ZipFile(out / "BlenderConnector_Addon_v0.0.7.zip", "w", ZIP_DEFLATED) as z:
    for p in sorted(addon.glob("*.py")):
        z.write(p, "blender_connector/" + p.name)
shutil.copytree(app, out / "BlenderConnector", dirs_exist_ok=True)
shutil.copy2(root / "06_Installers/Windows/PILOT_TR.md", out / "PILOT_TR.md")
with ZipFile(root / "BlenderConnector_Windows_Pilot_v0.0.7.zip", "w", ZIP_DEFLATED) as z:
    for p in sorted(out.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(out))
p = root / "BlenderConnector_Windows_Pilot_v0.0.7.zip"
(root / "BlenderConnector_Windows_Pilot_v0.0.7.sha256").write_text(
    hashlib.sha256(p.read_bytes()).hexdigest() + "  " + p.name + "\n", encoding="ascii")
