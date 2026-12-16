"""Real stdio subprocess, synthetic bridge snapshots; not a ChatGPT invocation."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from bridge_test_support import pumped

ROOT = Path(__file__).resolve().parents[1]
SERVER = ROOT / "03_MCP_Server/server.py"
spec = importlib.util.spec_from_file_location("mcp_test_bridge",ROOT/"04_Blender_Addon/blender_connector/bridge.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

def req(method,params=None,id=1):
    return {"jsonrpc":"2.0","id":id,"method":method,"params":params or {}}

def call(name,args=None):
    return req("tools/call",{"name":name,"arguments":args or {}},3)

def run(*messages,pairing=None,init=True):
    env = dict(os.environ)
    env.pop("BLENDER_CONNECTOR_PAIRING",None)
    if pairing is not None:
        env["BLENDER_CONNECTOR_PAIRING"]=pairing
    prefix = [req("initialize",{"protocolVersion":"2025-11-25"}),
              {"jsonrpc":"2.0","method":"notifications/initialized"}] if init else []
    p = subprocess.run([sys.executable,str(SERVER)],input="".join(json.dumps(m)+"\n" for m in prefix+list(messages)),
                       text=True,capture_output=True,timeout=8,check=True,env=env)
    assert not p.stderr,p.stderr
    return [json.loads(l) for l in p.stdout.splitlines()][int(init):]

def data(response):
    return json.loads(response["result"]["content"][0]["text"])

class MCPTests(unittest.TestCase):
    def setUp(self):
        self.bridge = pumped(mod.Bridge)()
        self.bridge.start()
        self.addCleanup(self.bridge.stop)
        self.pairing=json.dumps({"endpoint":self.bridge.endpoint,"token":self.bridge.token})
        self.bridge.publish({"scene":"Synthetic","object_count":1,"objects_truncated":False,
            "units":{"system":"METRIC","scale_length":1.0},
            "objects":[{"name":"Cube","type":"MESH","dimensions_bu":[2,2,2],"private_path":"omit-me"}],
            "file_path":"omit-me"})

    def test_initialize_required(self):
        r,=run(req("tools/list"),init=False)
        self.assertEqual(r["error"]["code"],-32002)

    def test_negotiation_and_ready_transition(self):
        for requested in ("2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25", "future"):
            with self.subTest(requested=requested):
                init = req("initialize", {"protocolVersion": requested}, "init")
                hello, early, duplicate, ready = run(
                    init, {"jsonrpc": "2.0", "method": "notifications/initialized", "params": []},
                    req("tools/list"), init,
                    {"jsonrpc": "2.0", "method": "notifications/initialized"},
                    req("tools/list", id="list"), init=False)
                self.assertEqual(hello["id"], "init")
                expected = "2025-11-25" if requested == "future" else requested
                self.assertEqual(hello["result"]["protocolVersion"], expected)
                self.assertEqual(early["error"]["code"], -32002)
                self.assertEqual(duplicate["error"]["code"], -32600)
                self.assertEqual(ready["id"], "list")
                self.assertEqual(len(ready["result"]["tools"]), 3)

    def test_invalid_version_does_not_initialize(self):
        invalid, valid = run(req("initialize", {"protocolVersion": []}),
                             req("initialize", {"protocolVersion": "2025-11-25"}, 2), init=False)
        self.assertEqual(invalid["error"]["code"], -32602)
        self.assertIn("serverInfo", valid["result"])

    def test_bad_ids_are_not_reflected_or_fatal(self):
        invalid = [None, True, [], {"private": "omit-me"}, 1.5]
        rows = run(*(req("ping", id=i) for i in invalid), req("ping", id=0))
        self.assertEqual(len(rows), len(invalid) + 1)
        for row in rows[:-1]:
            self.assertIsNone(row["id"])
            self.assertEqual(row["error"]["code"], -32600)
        self.assertEqual(rows[-1], {"jsonrpc": "2.0", "id": 0, "result": {}})

    def test_overflowing_id_keeps_stdio_alive(self):
        payload = ('{"jsonrpc":"2.0","id":1e999,"method":"ping"}\n'
                   '{"jsonrpc":"2.0","id":2,"method":"ping"}\n')
        proc = subprocess.run([sys.executable, str(SERVER)], input=payload,
                              text=True, capture_output=True, timeout=8, check=True, env={
                                  k: v for k, v in os.environ.items() if k != "BLENDER_CONNECTOR_PAIRING"
                              })
        bad, good = map(json.loads, proc.stdout.splitlines())
        self.assertEqual(bad["error"]["code"], -32600)
        self.assertIsNone(bad["id"])
        self.assertEqual(good["result"], {})

    def test_tool_list(self):
        r,=run(req("tools/list"))
        self.assertEqual({t["name"] for t in r["result"]["tools"]},
                         {"connector_ping","blender_connection_status","blender_scene_info"})
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in r["result"]["tools"]))

    def test_ping(self):
        r,=run(call("connector_ping",{"challenge":"BC-TEST-004"}))
        self.assertEqual(data(r)["challenge"],"BC-TEST-004")

    def test_not_paired(self):
        r,=run(call("blender_scene_info"))
        self.assertTrue(r["result"]["isError"])
        self.assertEqual(data(r)["status"],"not_paired")

    def test_status(self):
        r,=run(call("blender_connection_status"),pairing=self.pairing)
        self.assertTrue(data(r)["snapshot_ready"])

    def test_scene(self):
        r,=run(call("blender_scene_info"),pairing=self.pairing)
        self.assertFalse(r["result"]["isError"])
        self.assertEqual(data(r)["data"]["objects"][0]["dimensions_bu"],[2,2,2])
        self.assertNotIn("omit-me",json.dumps(r))
        self.assertNotIn(self.bridge.token,json.dumps(r))

    def test_no_remote_pairing(self):
        r,=run(call("blender_scene_info"),pairing=json.dumps({"endpoint":"http://example.com:80","token":"x"*43}))
        self.assertEqual(data(r)["status"],"not_paired")

    def test_wrong_token(self):
        r,=run(call("blender_scene_info"),pairing=json.dumps({"endpoint":self.bridge.endpoint,"token":"x"*43}))
        self.assertEqual(data(r)["status"],"unavailable")

    def test_stale(self):
        self.bridge.invalidate()
        r,=run(call("blender_scene_info"),pairing=self.pairing)
        self.assertTrue(r["result"]["isError"])

    def test_no_tool_pairing(self):
        r,=run(call("blender_scene_info",{"pairing":self.pairing}))
        self.assertEqual(r["error"]["code"],-32602)
        self.assertNotIn(self.bridge.token,json.dumps(r))

    def test_no_mutation(self):
        r,=run(call("execute_python"))
        self.assertEqual(r["error"]["code"],-32602)

    def test_stop(self):
        self.bridge.stop()
        r,=run(call("blender_scene_info"),pairing=self.pairing)
        self.assertTrue(r["result"]["isError"])
