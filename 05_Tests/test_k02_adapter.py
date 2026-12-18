"""Offline source contract: fake transport only, no Blender, no tunnel."""
import json
import sys
import unittest
import uuid
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "03_MCP_Server"))
from k02_candidate import K02Client, K02Adapter
from write_client import ClientError
from mcp_test_support import req, call, data

OP = str(uuid.uuid4())
OBJ = str(uuid.uuid4())
PAIRING = json.dumps({"endpoint": "127.0.0.1:1", "protocol": "bc-write-v2", "token": "x"*43})


def view():
    return {"operation_id": OP, "state": "applied", "preview": {
        "name": "Cylinder", "diameter_mm": 100, "height_mm": 20},
        "payload_hash": "a"*64, "revision": 0, "result": {
        "operation_id": OP, "object_id": OBJ, "name": "Cylinder",
        "measured_mm": [100,100,20], "revision": 1}}


class Fake(K02Client):
    def __init__(self, reply=None):
        super().__init__(PAIRING)
        self.reply = view() if reply is None else reply
        self.calls = []

    def _request(self, route, args):
        self.calls.append((route, args))
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


class K02AdapterTests(unittest.TestCase):
    def adapter(self, client=None):
        a = K02Adapter(client)
        a.response(req("initialize", {"protocolVersion":"2025-11-25"}))
        a.response({"jsonrpc":"2.0","method":"notifications/initialized"})
        return a

    def test_disabled_and_catalog(self):
        a = self.adapter()
        self.assertEqual([t["name"] for t in a.response(req("tools/list"))["result"]["tools"]],
                         ["blender_write_status"])
        self.assertEqual(a.response(call("blender_apply_operation", {"operation_id":OP}))["error"]["code"], -32602)
        a = self.adapter(Fake())
        tools = {t["name"]:t for t in a.response(req("tools/list"))["result"]["tools"]}
        self.assertEqual(len(tools), 4)
        self.assertNotIn("geometry disabled", tools["blender_write_status"]["description"])
        self.assertIn("measured result", tools["blender_operation_status"]["description"])
        self.assertNotIn("blender_approve", tools)
        self.assertFalse(tools["blender_apply_operation"]["annotations"]["readOnlyHint"])
        self.assertFalse(tools["blender_apply_operation"]["annotations"]["idempotentHint"])
        self.assertTrue(tools["blender_apply_operation"]["annotations"]["destructiveHint"])

    def test_typed_apply_no_hash(self):
        c = Fake()
        a = self.adapter(c)
        r = data(a.response(call("blender_apply_operation", {"operation_id":OP})))
        self.assertEqual(r["result"]["object_id"], OBJ)
        self.assertNotIn("payload_hash", r)
        self.assertEqual(c.calls, [("apply", {"operation_id":OP})])

    def test_invalid_input_never_dispatches(self):
        c = Fake()
        a = self.adapter(c)
        for args in ({"operation_id": "invalid"}, {"operation_id": OP, "diameter_mm":100}, {}):
            a.response(call("blender_apply_operation", args))
        self.assertEqual(c.calls, [])

    def test_lost_or_bad_response_never_retries(self):
        for reply in (ClientError("unavailable"), ClientError("incompatible_bridge"),
                      dict(view(), result={}), dict(view(), state="pending")):
            c = Fake(reply)
            with self.assertRaisesRegex(ClientError, "outcome_unknown"):
                c.apply(OP)
            self.assertEqual(c.calls, [("apply", {"operation_id":OP})])

    def test_local_approval_error_preserved(self):
        c = Fake(ClientError("approval_required"))
        with self.assertRaisesRegex(ClientError, "approval_required"):
            c.apply(OP)
        self.assertEqual(len(c.calls), 1)

    def test_rejects_wrong_result_measurement(self):
        p = view()
        p["result"]["measured_mm"] = [100,100,21]
        with self.assertRaisesRegex(ClientError, "outcome_unknown"):
            Fake(p).apply(OP)
