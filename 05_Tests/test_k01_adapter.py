"""K01h stdio source tests; no local installation."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
import uuid
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"03_MCP_Server"))
from write_client import WriteClient, ClientError, plan_ok
from mcp_test_support import req,call,data


def pairing(endpoint="127.0.0.1:1",protocol="bc-write-v2"):
    return json.dumps({"endpoint":endpoint,"protocol":protocol,"token":"x"*43})


def run(*messages,enabled=False,raw=None):
    env=dict(os.environ)
    for k in ("BLENDER_CONNECTOR_K01_PLAN","BLENDER_CONNECTOR_K01_PAIRING","BLENDER_CONNECTOR_TUNNEL_REINIT"):
        env.pop(k,None)
    if enabled:
        env["BLENDER_CONNECTOR_K01_PLAN"]="1"
    if raw:
        env["BLENDER_CONNECTOR_K01_PAIRING"]=raw
    prefix=[req("initialize",{"protocolVersion":"2025-11-25"}),{"jsonrpc":"2.0","method":"notifications/initialized"}]
    exe=env.get("BC_TEST_K01_EXE")
    p=subprocess.run([exe] if exe else [sys.executable,str(ROOT/"03_MCP_Server/write_adapter.py")],
        input="".join(json.dumps(m)+"\n" for m in prefix+list(messages)),text=True,capture_output=True,
        env=env,timeout=30,check=True)
    assert not p.stderr,p.stderr
    return [json.loads(l) for l in p.stdout.splitlines()][1:]


class CandidateTests(unittest.TestCase):
    def test_default_disabled(self):
        a,b=run(req("tools/list"),call("blender_plan_create_cylinder"),raw=pairing())
        self.assertEqual([t["name"] for t in a["result"]["tools"]],["blender_write_status"])
        self.assertEqual(data(b),{"error":"write_disabled"})

    def test_catalog_and_no_apply_or_approval(self):
        a,b,c=run(req("tools/list"),call("blender_apply_operation"),call("blender_approve"),
                  enabled=True,raw=pairing())
        ts={t["name"]:t for t in a["result"]["tools"]}
        self.assertEqual(set(ts),{"blender_write_status","blender_plan_create_cylinder","blender_operation_status"})
        self.assertFalse(ts["blender_plan_create_cylinder"]["annotations"]["readOnlyHint"])
        self.assertFalse(ts["blender_plan_create_cylinder"]["annotations"]["idempotentHint"])
        self.assertEqual(b["error"]["code"],-32602)
        self.assertEqual(c["error"]["code"],-32602)

    def test_bad_pairings(self):
        for raw in (pairing(protocol="v1"),pairing("localhost:1"),pairing("127.0.0.1:65536"),
                    pairing("127.0.0.1:1/x"),'{"endpoint":"x","endpoint":"y"}'):
            with self.assertRaises(ClientError):
                WriteClient(raw)

    def test_type_validation(self):
        p=dict(session_id=str(uuid.uuid4()),scene_id=str(uuid.uuid4()),request_id=str(uuid.uuid4()),
               revision=0,name="Cylinder",diameter_mm=100,height_mm=20)
        self.assertTrue(plan_ok(p))
        for v in (True,float("nan"),float("inf"),0,1001,10**400,"20"):
            self.assertFalse(plan_ok(dict(p,height_mm=v)))
        self.assertFalse(plan_ok(dict(p,revision=True)))
        self.assertFalse(plan_ok(dict(p,extra=1)))

    def test_invalid_plan_before_network(self):
        a,=run(call("blender_plan_create_cylinder",{"name":"bad"}),enabled=True,raw=pairing())
        self.assertEqual(data(a),{"error":"invalid_input"})

    def test_private_transport_disallows_other_routes(self):
        c=WriteClient(pairing())
        with self.assertRaisesRegex(ClientError,"invalid_input"):
            c._request("apply",{})
