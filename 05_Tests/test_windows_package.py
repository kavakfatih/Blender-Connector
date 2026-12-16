"""Archive layout tests use inert bytes. Windows CI separately runs the real EXE."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "06_Installers/Windows"))
import package_probe as build
from windows_probe_binary import catalog_probe


class WindowsPackageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="BC package ")
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "probe"
        shutil.copytree(build.SOURCE, self.source)
        self.exe = self.root / "stub"
        self.exe.write_bytes(b"inert fixture")

    def test_catalog_resolves_to_exact_standalone_plugin(self):
        plain = build.package(self.source, self.exe, self.root)
        local = build.package(self.source, self.exe, self.root, catalog=True)
        with ZipFile(local) as catalog, ZipFile(plain) as plugin:
            index = ".agents/plugins/marketplace.json"
            entry, = json.loads(catalog.read(index))["plugins"]
            self.assertEqual(entry["source"]["source"], "local")
            self.assertEqual(entry["source"]["path"], "./plugins/blender-connector-probe-windows")
            prefix = entry["source"]["path"][2:] + "/"
            self.assertEqual(entry["name"], json.loads(plugin.read("plugin.json"))["name"])
            self.assertEqual(set(catalog.namelist()), {index} | {prefix + f for f in plugin.namelist()})
            for f in plugin.namelist():
                self.assertEqual(catalog.read(prefix + f), plugin.read(f))
            self.assertEqual(plugin.read("server/BlenderConnectorProbe.exe"), self.exe.read_bytes())
        for archive in (plain, local):
            self.assertEqual(archive.with_suffix(".sha256").read_text().split(),
                             [hashlib.sha256(archive.read_bytes()).hexdigest(), archive.name])

    def test_rejects_launcher_drift(self):
        for filename in ("mcp.json", ".mcp.json"):
            with self.subTest(filename=filename):
                path = self.source / filename
                data = json.loads(path.read_text())
                data["mcpServers"]["blender-probe-windows"]["command"] = "python3"
                path.write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    build.package(self.source, self.exe, self.root, catalog=True)
                shutil.copyfile(build.SOURCE / filename, path)

    def test_extracted_catalog_resolves_only_expected_executable(self):
        local = build.package(self.source, self.exe, self.root, catalog=True)
        extracted = self.root / "extracted catalog"
        with ZipFile(local) as archive:
            archive.extractall(extracted)
        target, cwd = catalog_probe(extracted)
        self.assertEqual(target, (extracted / build.PREFIX / build.EXE).resolve())
        self.assertEqual(cwd, (extracted / build.PREFIX).resolve())

        market_path = extracted / build.CATALOG
        market = json.loads(market_path.read_text(encoding="utf-8"))
        market["plugins"][0]["source"]["path"] = "../probe"
        market_path.write_text(json.dumps(market), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unexpected local catalog entry"):
            catalog_probe(extracted)
