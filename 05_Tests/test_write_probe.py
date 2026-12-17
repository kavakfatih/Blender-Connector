"""K00 real stdio process tests; not live ChatGPT acceptance."""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
READ = "connector_counter_read"
WRITE = "connector_counter_increment"
CANARY = "K00-TEST-SECRET-CANARY"


class Child:
    def __init__(self, enabled=False, reinit=False):
        env = dict(os.environ)
        for key in ("BLENDER_CONNECTOR_K00_WRITE", "BLENDER_CONNECTOR_TUNNEL_REINIT"):
            env.pop(key, None)
        if enabled:
            env["BLENDER_CONNECTOR_K00_WRITE"] = "1"
        if reinit:
            env["BLENDER_CONNECTOR_TUNNEL_REINIT"] = "1"
        env["CONTROL_PLANE_API_KEY"] = CANARY
        env["BLENDER_CONNECTOR_PAIRING"] = CANARY
        env["OPENAI_API_KEY"] = CANARY
        exe = env.get("BC_TEST_WRITE_PROBE_EXE")
        self.proc = subprocess.Popen([exe] if exe else [sys.executable, str(ROOT / "03_MCP_Server/write_probe.py")],
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     text=True, encoding="utf-8", env=env)
        self.serial = 0

    def close(self):
        # Always reap the real child, including on a failed assertion.
        self.proc.stdin.close()
        try:
            self.proc.wait(timeout=30)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
            raise
        finally:
            self.proc.stdout.close()
            err = self.proc.stderr.read()
            self.proc.stderr.close()
        if self.proc.returncode or err:
            raise AssertionError("Probe exited with error")

    def send(self, value):
        self.proc.stdin.write(json.dumps(value) + "\n")
        self.proc.stdin.flush()

    def request(self, method, params=None):
        self.serial += 1
        self.send({"jsonrpc": "2.0", "id": self.serial, "method": method, "params": params or {}})
        line = self.proc.stdout.readline()
        assert CANARY not in line
        response = json.loads(line)
        assert response["id"] == self.serial
        return response

    def initialize(self, notify=True):
        hello = self.request("initialize", {"protocolVersion": "2025-11-25"})
        if notify:
            self.notify()
        return hello

    def notify(self):
        self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def call(self, name, args=None):
        return self.request("tools/call", {"name": name, "arguments": args or {}})


def data(response):
    return json.loads(response["result"]["content"][0]["text"])


def operation(session):
    return {"session_id": session, "request_id": str(uuid.uuid4())}


class WriteProbeTests(unittest.TestCase):
    def child(self, enabled=False, reinit=False):
        child = Child(enabled, reinit)
        self.addCleanup(child.close)
        return child

    def start(self, enabled=False, reinit=False):
        child = self.child(enabled, reinit)
        self.assertEqual(child.initialize()["result"]["serverInfo"]["version"], "0.0.11-k00")
        return child

    def test_default_read_only(self):
        c = self.start()
        self.assertEqual([t["name"] for t in c.request("tools/list")["result"]["tools"]], [READ])
        s = data(c.call(READ))
        self.assertFalse(s["write_enabled"])
        denied = c.call(WRITE, operation(s["session_id"]))
        self.assertTrue(denied["result"]["isError"])
        self.assertEqual(data(denied)["status"], "write_disabled")
        self.assertEqual(data(c.call(READ))["counter"], 0)

    def test_annotation_and_discovery(self):
        c = self.start(True)
        tools = {t["name"]: t for t in c.request("tools/list")["result"]["tools"]}
        self.assertEqual(set(tools), {READ, WRITE})
        self.assertEqual(tools[WRITE]["annotations"], {"readOnlyHint": False, "destructiveHint": False,
                                                      "idempotentHint": True, "openWorldHint": False})
        self.assertTrue(tools[READ]["annotations"]["readOnlyHint"])
        self.assertFalse(tools[WRITE]["inputSchema"]["additionalProperties"])
        self.assertEqual(set(tools[WRITE]["inputSchema"]["required"]), {"request_id", "session_id"})

    def test_real_mutation_and_replay(self):
        c = self.start(True)
        initial = data(c.call(READ))
        self.assertEqual(initial["counter"], 0)
        op = operation(initial["session_id"])
        result = c.call(WRITE, op)
        self.assertFalse(result["result"]["isError"])
        first = data(result)
        self.assertEqual((first["before"], first["after"], first["counter"], first["replayed"]), (0, 1, 1, False))
        self.assertEqual(data(c.call(READ))["counter"], 1)
        again = data(c.call(WRITE, op))
        self.assertEqual((again["before"], again["after"], again["counter"], again["replayed"]), (0, 1, 1, True))
        self.assertEqual(again["request_id"], op["request_id"])
        self.assertEqual(data(c.call(READ))["counter"], 1)

    def test_invalid_and_unknown_inputs_no_mutation(self):
        c = self.start(True)
        s = data(c.call(READ))["session_id"]
        op = operation(s)
        for bad in ({}, {**op, "delta": 9}, {**op, "request_id": True}, {**op, "request_id": "bad"},
                    {**op, "session_id": []}):
            self.assertEqual(c.call(WRITE, bad)["error"]["code"], -32602)
        wrong = c.call(WRITE, operation(str(uuid.uuid4())))
        self.assertTrue(wrong["result"]["isError"])
        self.assertEqual(data(wrong)["status"], "wrong_session")
        for name in ("execute_python", "blender_scene_info", "blender_connection_status", "save_file"):
            self.assertEqual(c.call(name)["error"]["code"], -32602)
        self.assertEqual(c.call(READ, {"extra": 1})["error"]["code"], -32602)
        self.assertEqual(data(c.call(READ))["counter"], 0)

    def test_limit_preserves_replay(self):
        c = self.start(True)
        s = data(c.call(READ))["session_id"]
        first = operation(s)
        for i in range(128):
            self.assertEqual(data(c.call(WRITE, first if i == 0 else operation(s)))["counter"], i + 1)
        denied = c.call(WRITE, operation(s))
        self.assertTrue(denied["result"]["isError"])
        self.assertEqual(data(denied)["status"], "limit_reached")
        replay = data(c.call(WRITE, first))
        self.assertTrue(replay["replayed"])
        self.assertEqual((replay["after"], replay["counter"]), (1, 128))

    def test_restart_new_session(self):
        c = self.start(True)
        old = data(c.call(READ))["session_id"]
        op = operation(old)
        self.assertEqual(data(c.call(WRITE, op))["counter"], 1)
        # Close first process before creating the next one.
        self._cleanups.pop()
        c.close()
        other = self.start(True)
        new = data(other.call(READ))
        self.assertNotEqual(new["session_id"], old)
        self.assertEqual(new["counter"], 0)
        self.assertEqual(data(other.call(WRITE, op))["status"], "wrong_session")

    def test_reinitialize_same_child_preserves_state(self):
        c = self.start(True, True)
        op = operation(data(c.call(READ))["session_id"])
        c.call(WRITE, op)
        c.initialize(notify=False)
        self.assertEqual(c.call(WRITE, op)["error"]["code"], -32002)
        c.notify()
        self.assertTrue(data(c.call(WRITE, op))["replayed"])
        self.assertEqual(data(c.call(READ))["counter"], 1)

    def test_handshake_and_strict_reinit(self):
        c = self.child(True)
        self.assertEqual(c.request("tools/list")["error"]["code"], -32002)
        c.initialize(notify=False)
        self.assertEqual(c.call(READ)["error"]["code"], -32002)
        c.notify()
        self.assertEqual(c.initialize(notify=False)["error"]["code"], -32600)
        self.assertEqual(data(c.call(READ))["counter"], 0)

    def test_bad_request_id_and_duplicate_key(self):
        c = self.start(True)
        c.send({"jsonrpc": "2.0", "id": True, "method": "ping"})
        self.assertEqual(json.loads(c.proc.stdout.readline())["error"]["code"], -32600)
        c.proc.stdin.write('{"jsonrpc":"2.0","id":9,"method":"ping","method":"tools/list"}\n')
        c.proc.stdin.flush()
        self.assertEqual(json.loads(c.proc.stdout.readline())["error"]["code"], -32700)
        self.assertEqual(data(c.call(READ))["counter"], 0)


if __name__ == "__main__":
    unittest.main()
