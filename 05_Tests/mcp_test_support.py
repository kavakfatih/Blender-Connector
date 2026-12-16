"""Drive the repository's stdio MCP adapter in a child process."""
import json
import os
from pathlib import Path
import subprocess
import sys

SERVER = Path(__file__).resolve().parents[1] / "03_MCP_Server/server.py"


def req(method, params=None, id=1):
    return {"jsonrpc": "2.0", "id": id, "method": method, "params": params or {}}


def call(name, args=None):
    return req("tools/call", {"name": name, "arguments": args or {}}, 3)


def run(*messages, pairing=None, init=True):
    env = dict(os.environ)
    env.pop("BLENDER_CONNECTOR_PAIRING", None)
    if pairing is not None:
        env["BLENDER_CONNECTOR_PAIRING"] = pairing
    prefix = [req("initialize", {"protocolVersion": "2025-11-25"}),
              {"jsonrpc": "2.0", "method": "notifications/initialized"}] if init else []
    proc = subprocess.run(
        [sys.executable, str(SERVER)], input="".join(json.dumps(m) + "\n" for m in prefix + list(messages)),
        text=True, capture_output=True, timeout=8, check=True, env=env,
    )
    assert not proc.stderr, proc.stderr
    return [json.loads(line) for line in proc.stdout.splitlines()][int(init):]


def data(response):
    return json.loads(response["result"]["content"][0]["text"])
