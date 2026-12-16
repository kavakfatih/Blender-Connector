"""Smoke test the frozen Windows probe without registering a plugin."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "06_Installers/Windows"))
import package_probe


def catalog_probe(root):
    root = root.resolve()
    market = json.loads((root / package_probe.CATALOG).read_text(encoding="utf-8"))
    entry, = market["plugins"]
    expected_path = "./" + package_probe.PREFIX.rstrip("/")
    if (entry["name"] != package_probe.PLUGIN
            or entry["source"] != {"source": "local", "path": expected_path}):
        raise ValueError("Unexpected local catalog entry")
    plugin = (root / expected_path).resolve()
    exe = (plugin / package_probe.EXE).resolve()
    if not plugin.is_relative_to(root) or not exe.is_relative_to(plugin) or not exe.is_file():
        raise ValueError("Probe executable missing or outside the catalog plugin")
    package_probe.validate(plugin)
    return exe, plugin


def check(target, cwd, challenge):
    protocol = "2025-11-25"
    messages = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": protocol, "capabilities": {},
            "clientInfo": {"name": "blender-connector-smoke", "version": "1"},
        }},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {
            "name": "connector_ping", "arguments": {"challenge": challenge},
        }},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {
            "name": "execute_python", "arguments": {},
        }},
    ]
    env = dict(os.environ)
    for key in ("PYTHONHOME", "PYTHONPATH", "BLENDER_CONNECTOR_PAIRING"):
        env.pop(key, None)
    env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
    proc = subprocess.run(
        [str(target)], input="".join(json.dumps(m) + "\n" for m in messages),
        capture_output=True, encoding="utf-8", timeout=45, check=True, env=env, cwd=cwd,
    )
    assert not proc.stderr
    print("PROBE_PROCESS_OK", flush=True)
    rows = [json.loads(line) for line in proc.stdout.splitlines()]
    assert [r["id"] for r in rows] == [1, 2, 3, 4]
    hello = rows[0]["result"]
    assert hello["protocolVersion"] == protocol and "tools" in hello["capabilities"]
    assert hello["serverInfo"] == {"name": package_probe.PLUGIN, "version": "0.0.3"}
    print("PROBE_INITIALIZE_OK")
    tools = rows[1]["result"]["tools"]
    assert [tool["name"] for tool in tools] == ["connector_ping"]
    assert tools[0]["annotations"]["readOnlyHint"] is True
    print("PROBE_TOOLS_LIST_OK")
    result = rows[2]["result"]
    assert result["isError"] is False
    payload = json.loads(result["content"][0]["text"])
    assert payload == {"status": "ok", "challenge": challenge, "runtime_os": "Windows",
                       "probe_version": "0.0.3", "blender_connected": False}
    assert rows[3]["error"]["code"] == -32602
    print("FROZEN_PROBE_OK", json.dumps(payload))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, metavar="FOLDER",
                        help="use the existing trusted extracted BC006 or Local package")
    args = parser.parse_args()
    if os.name != "nt" or not __debug__:
        parser.error("Run on Windows with assertions enabled")
    if args.catalog:
        try:
            target, cwd = catalog_probe(args.catalog)
        except (OSError, ValueError, TypeError, KeyError):
            sys.exit("PROBE_CATALOG_FAILED: expected the extracted Windows probe and matching manifests")
        print("PROBE_CATALOG_OK", flush=True)
        challenge = "BC-TEST-007-STDIO"
    else:
        with tempfile.TemporaryDirectory(prefix="connector probe ") as tmp:
            target = Path(tmp) / Path(package_probe.EXE).name
            shutil.copy2(ROOT / "dist" / target.name, target)
            run_check(target, tmp, "BC-TEST-005")
        return
    run_check(target, cwd, challenge)


def run_check(target, cwd, challenge):
    try:
        check(target, cwd, challenge)
    except (OSError, subprocess.SubprocessError) as exc:
        sys.exit("PROBE_PROCESS_FAILED: " + type(exc).__name__)
    except (AssertionError, ValueError, TypeError, KeyError, IndexError):
        sys.exit("PROBE_PROTOCOL_FAILED")


if __name__ == "__main__":
    main()
