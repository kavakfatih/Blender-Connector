"""Real stdio subprocess, synthetic bridge snapshots; not a ChatGPT invocation."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from bridge_test_support import pumped
from mcp_test_support import SERVER, call, data, req, run, server_command

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("mcp_test_bridge",ROOT/"04_Blender_Addon/blender_connector/bridge.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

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

    def test_tunnel_reinitializes_same_child(self):
        hello = req("initialize", {"protocolVersion": "2025-11-25"}, "refresh")
        notify = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        first, second, early, listing, scene, third, early_again, ping = run(
            call("connector_ping", {"challenge": "FIRST"}),
            hello, call("blender_scene_info"), notify, req("tools/list"),
            call("blender_scene_info"), hello, req("tools/list"), notify,
            call("connector_ping", {"challenge": "AFTER-REFRESH"}),
            pairing=self.pairing, tunnel_reinit=True)
        self.assertEqual(data(first)["challenge"], "FIRST")
        self.assertEqual(second["result"]["serverInfo"]["version"], "0.0.10")
        self.assertEqual(early["error"]["code"], -32002)
        self.assertEqual({t["name"] for t in listing["result"]["tools"]},
                         {"connector_ping", "blender_connection_status", "blender_scene_info"})
        self.assertEqual(data(scene)["status"], "ok")
        self.assertEqual(data(scene)["data"]["objects"][0]["dimensions_bu"], [2,2,2])
        self.assertEqual(third["result"]["protocolVersion"], "2025-11-25")
        self.assertEqual(early_again["error"]["code"], -32002)
        self.assertEqual(data(ping)["challenge"], "AFTER-REFRESH")
        self.assertNotIn(self.bridge.token, json.dumps([first, second, listing, scene, third, ping]))

    def test_tunnel_reinit_invalid_request_does_not_change_ready(self):
        invalid, ping = run(req("initialize", {"protocolVersion": []}),
                            call("connector_ping", {"challenge": "STILL-READY"}),
                            tunnel_reinit=True)
        self.assertEqual(invalid["error"]["code"], -32602)
        self.assertEqual(data(ping)["challenge"], "STILL-READY")

    def test_tunnel_reinit_does_not_grant_pairing_or_write(self):
        hello = req("initialize", {"protocolVersion": "2025-11-25",
                                  "pairing": self.pairing})
        notify = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        _, scene, write = run(hello, notify, call("blender_scene_info"),
                              call("execute_python"), tunnel_reinit=True)
        self.assertEqual(data(scene)["status"], "not_paired")
        self.assertEqual(write["error"]["code"], -32602)
        self.assertNotIn(self.bridge.token, json.dumps([scene, write]))

    def test_tunnel_reinit_does_not_restore_revoked_bridge(self):
        self.bridge.stop()
        hello = req("initialize", {"protocolVersion": "2025-11-25"})
        notify = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        _, status, scene = run(hello, notify, call("blender_connection_status"),
                               call("blender_scene_info"), pairing=self.pairing,
                               tunnel_reinit=True)
        for response in (status, scene):
            self.assertTrue(response["result"]["isError"])
            self.assertEqual(data(response)["status"], "unavailable")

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
        proc = subprocess.run(server_command(), input=payload,
                              text=True, capture_output=True, timeout=30, check=True, env={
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

    def test_runtime_key_not_returned(self):
        from unittest.mock import patch
        canary = "BC-TEST-KEY-CANARY-NOT-A-REAL-KEY"
        with patch.dict(os.environ, {"CONTROL_PLANE_API_KEY": canary}):
            rows = run(req("tools/list"), call("connector_ping", {"challenge":"BC-KEY-CHECK"}),
                       call("blender_scene_info"), pairing=self.pairing)
        self.assertNotIn(canary, json.dumps(rows))
        self.assertNotIn(self.bridge.token, json.dumps(rows))
        self.assertEqual(data(rows[-1])["status"], "ok")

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

    def test_k05_rollback_rejects_cached_write_tools_after_refresh(self):
        from unittest.mock import patch
        legacy_tools = {"connector_ping", "blender_connection_status", "blender_scene_info"}
        write_tools = ("blender_write_status", "blender_plan_create_cylinder",
                       "blender_operation_status", "blender_apply_operation",
                       "execute_python", "execute_shell")
        hello = req("initialize", {"protocolVersion": "2025-11-25"})
        notify = {"jsonrpc": "2.0", "method": "notifications/initialized"}
        # Synthetic stale opt-in only: the local 05J entrypoint must never
        # advertise or dispatch K04 tools, even after a logical refresh.
        with patch.dict(os.environ, {"BLENDER_CONNECTOR_K04_APPLY": "1",
                                    "BLENDER_CONNECTOR_K04_PAIRING": "synthetic-invalid"}):
            listing, refreshed, after, scene, *denied = run(
                req("tools/list"), hello, notify, req("tools/list"),
                call("blender_scene_info"), *(call(name) for name in write_tools),
                pairing=self.pairing, tunnel_reinit=True)
        self.assertEqual(refreshed["result"]["serverInfo"]["version"], "0.0.10")
        for row in (listing, after):
            self.assertEqual({t["name"] for t in row["result"]["tools"]}, legacy_tools)
            self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in row["result"]["tools"]))
        self.assertEqual(data(scene)["status"], "ok")
        for row in denied:
            self.assertEqual(row["error"]["code"], -32602)
        self.assertNotIn(self.bridge.token, json.dumps([listing, refreshed, after, scene, denied]))

    def test_k05_rollback_rejects_v4_pairing(self):
        v4 = json.dumps({"protocol": "bc-write-v4",
                         "endpoint": self.bridge.endpoint.removeprefix("http://"),
                         "token": self.bridge.token})
        status, scene = run(call("blender_connection_status"), call("blender_scene_info"),
                            pairing=v4, tunnel_reinit=True)
        for row in (status, scene):
            self.assertTrue(row["result"]["isError"])
            self.assertEqual(data(row)["status"], "not_paired")
        self.assertNotIn(self.bridge.token, json.dumps([status, scene]))
