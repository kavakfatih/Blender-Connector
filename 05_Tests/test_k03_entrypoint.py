"""External stdio source/frozen K03 test entrypoint; no Blender required."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
import uuid
ROOT = Path(__file__).resolve().parents[1]
from mcp_test_support import req, call, data

PAIR = json.dumps({"protocol":"bc-write-v2","endpoint":"127.0.0.1:1","token":"x"*43})
BLOCKED = ("CONTROL_PLANE_API_KEY","OPENAI_API_KEY","BLENDER_CONNECTOR_PAIRING",
           "BLENDER_CONNECTOR_TUNNEL_REINIT","BLENDER_CONNECTOR_K00_WRITE",
           "BLENDER_CONNECTOR_K01_PLAN","BLENDER_CONNECTOR_K01_PAIRING")


def run(*requests, flag=False, pairing=None, blocked=None, suffix=""):
    env = dict(os.environ)
    for key in (*BLOCKED, "BC_K03_TEST_PAIRING"):
        env.pop(key, None)
    if pairing is not None:
        env["BC_K03_TEST_PAIRING"] = pairing
    if blocked:
        env[blocked] = "synthetic-not-a-key"
    exe = env.get("BC_TEST_K03_EXE")
    command = [exe] if exe else [sys.executable,str(ROOT/"03_MCP_Server/k03_test_adapter.py")]
    if flag:
        command.append("--offline-test")
    messages = [req("initialize",{"protocolVersion":"2025-11-25"}),
                {"jsonrpc":"2.0","method":"notifications/initialized"},*requests]
    proc = subprocess.run(command,input="".join(json.dumps(m)+"\n" for m in messages)+suffix,
                          capture_output=True,text=True,env=env,timeout=30,check=True)
    assert not proc.stderr, "unexpected stderr"
    assert "x"*43 not in proc.stdout and "synthetic-not-a-key" not in proc.stdout
    replies = [json.loads(line) for line in proc.stdout.splitlines()]
    assert replies[0]["result"]["serverInfo"]["version"] == "0.0.13-k03-test"
    return replies[1:]


class K03EntrypointTests(unittest.TestCase):
    def catalog(self, **kw):
        a, = run(req("tools/list"), **kw)
        return {t["name"] for t in a["result"]["tools"]}

    def test_default_and_partial_opt_in_disabled(self):
        for kw in ({}, {"flag":True}, {"pairing":PAIR}, {"flag":True,"pairing":"invalid"}):
            self.assertEqual(self.catalog(**kw), {"blender_write_status"})

    def test_tunnel_environments_refused(self):
        for key in BLOCKED:
            with self.subTest(key=key):
                self.assertEqual(self.catalog(flag=True,pairing=PAIR,blocked=key), {"blender_write_status"})

    def test_enabled_catalog_and_invalid_calls(self):
        listing, apply, approve, py, shell = run(req("tools/list"),
            call("blender_apply_operation",{"operation_id":"invalid"}),
            call("blender_approve"),call("execute_python"),call("execute_shell"),
            flag=True,pairing=PAIR)
        self.assertEqual({t["name"] for t in listing["result"]["tools"]},
            {"blender_write_status","blender_plan_create_cylinder","blender_operation_status","blender_apply_operation"})
        self.assertEqual(data(apply), {"error":"invalid_input"})
        for item in (approve,py,shell):
            self.assertEqual(item["error"]["code"],-32602)

    def test_disabled_apply_and_strict_reinitialize(self):
        apply, again = run(call("blender_apply_operation",{"operation_id":str(uuid.uuid4())}),
                           req("initialize",{"protocolVersion":"2025-11-25"}))
        self.assertEqual(apply["error"]["code"],-32602)
        self.assertEqual(again["error"]["code"],-32600)

    def test_malformed_duplicate_nonfinite_and_oversize(self):
        replies = run(suffix='{"jsonrpc":"2.0","id":1,"id":2}\n{"id":NaN}\n'+" "*65537+"\n")
        self.assertEqual([r["error"]["code"] for r in replies],[-32700,-32700])
