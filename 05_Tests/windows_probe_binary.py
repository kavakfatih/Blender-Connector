"""Smoke test frozen stdio executable from a directory containing spaces."""
import json
import os
import subprocess
import tempfile
from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
exe = root / "dist" / "BlenderConnectorProbe.exe"
with tempfile.TemporaryDirectory(prefix="connector probe ") as tmp:
    target = Path(tmp) / exe.name
    shutil.copy2(exe, target)
    messages = [
        {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},
        {"jsonrpc":"2.0","method":"notifications/initialized"},
        {"jsonrpc":"2.0","id":2,"method":"tools/list"},
        {"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"connector_ping","arguments":{"challenge":"BC-TEST-005"}}},
        {"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"execute_python","arguments":{}}},
    ]
    env = dict(os.environ)
    for key in ("PYTHONHOME", "PYTHONPATH"):
        env.pop(key, None)
    env["PATH"] = str(Path(os.environ["SystemRoot"]) / "System32")
    proc = subprocess.run([str(target)], input="".join(json.dumps(m)+"\n" for m in messages),
        capture_output=True, text=True, timeout=45, check=True, env=env, cwd=tmp)
    assert not proc.stderr, proc.stderr
    rows = [json.loads(line) for line in proc.stdout.splitlines()]
    assert [r["id"] for r in rows] == [1,2,3,4]
    assert rows[0]["result"]["protocolVersion"] == "2025-11-25"
    assert [t["name"] for t in rows[1]["result"]["tools"]] == ["connector_ping"]
    payload = json.loads(rows[2]["result"]["content"][0]["text"])
    assert payload == {"status":"ok","challenge":"BC-TEST-005","runtime_os":"Windows","probe_version":"0.0.3","blender_connected":False}, payload
    assert rows[3]["error"]["code"] == -32602
    print("FROZEN_PROBE_OK",json.dumps(payload))
