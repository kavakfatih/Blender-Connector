"""K06e2 opt-in ledger contract; no bpy or runtime."""
import importlib
from pathlib import Path
import sys
import types
import unittest
import uuid

ROOT=Path(__file__).resolve().parents[1]/"04_Blender_Addon"/"blender_connector"
pkg=types.ModuleType("k06e2_ledger_candidate")
pkg.__path__=[str(ROOT)]
sys.modules[pkg.__name__]=pkg
ledger=importlib.import_module(pkg.__name__+".batch_ledger")
gate=importlib.import_module(pkg.__name__+".write_gate")


def uid():
    return str(uuid.uuid4())


class AppearanceLedgerTests(unittest.TestCase):
    def setUp(self):
        self.scene=uid()
        self.collection=uid()
        self.object=uid()
        self.op=uid()
        self.initial=ledger.Context(self.scene,self.collection,1,"a"*64,1,8,6,True)
        self.target=ledger.Context(self.scene,self.collection,2,"b"*64,1,8,6,True)
        self.entry={"operation_id":self.op,"operation":"assign_material",
                    "args":{"request_id":self.op,"object_id":self.object,
                            "expected_revision":1,"red":.2,"green":.3,"blue":.4,
                            "metallic":.8,"roughness":.3}}

    def error(self, code, fn):
        with self.assertRaises(gate.GateError) as exc:
            fn()
        self.assertEqual(str(exc.exception),code)

    def test_default_ledger_remains_pristine_only(self):
        self.error("unknown_operation",lambda:ledger.BatchLedger(uid(),[self.entry],self.initial))
        self.error("invalid_batch",lambda:ledger.BatchLedger(
            uid(),[self.entry],self.initial,allow_appearance="true"))

    def test_opt_in_claim_once_and_base_counts_unchanged(self):
        b=ledger.BatchLedger(uid(),[self.entry],self.initial,allow_appearance=True)
        h=b.prepare_local(self.op,self.initial,self.target,"c"*64)
        self.error("approval_required",lambda:b.claim_local(self.op,self.initial))
        b.approve_local(self.op,h,self.initial)
        self.assertTrue(b.claim_local(self.op,self.initial)["execute"])
        self.assertFalse(b.claim_local(self.op,self.initial)["execute"])
        self.assertEqual(b.settle_local(self.op,self.target)["state"],"applied")
        self.assertFalse(b.claim_local(self.op,self.target)["execute"])

    def test_new_operation_id_conflict(self):
        bad={**self.entry,"args":{**self.entry["args"],"request_id":uid()}}
        self.error("conflict",lambda:ledger.BatchLedger(
            uid(),[bad],self.initial,allow_appearance=True))

    def test_no_extra_schema_fields(self):
        bad={**self.entry,"args":{**self.entry["args"],"texture_path":"x"}}
        self.error("invalid_input",lambda:ledger.BatchLedger(
            uid(),[bad],self.initial,allow_appearance=True))

    def test_base_count_drift_rejected(self):
        b=ledger.BatchLedger(uid(),[self.entry],self.initial,allow_appearance=True)
        wrong=ledger.Context(self.scene,self.collection,2,"b"*64,1,24,26,True)
        self.error("invalid_preview",lambda:b.prepare_local(self.op,self.initial,wrong,"c"*64))

    def test_unknown_after_claim_stops_later_step(self):
        other=uid()
        next_step={"operation_id":other,"operation":"add_triangulate",
                   "args":{"request_id":other,"object_id":self.object,"expected_revision":2}}
        b=ledger.BatchLedger(uid(),[self.entry,next_step],self.initial,allow_appearance=True)
        h=b.prepare_local(self.op,self.initial,self.target,"c"*64)
        b.approve_local(self.op,h,self.initial)
        b.claim_local(self.op,self.initial)
        status=b.revoke_local()
        self.assertEqual(status["state"],"outcome_unknown")
        self.assertEqual([x["state"] for x in status["steps"]],["outcome_unknown","skipped"])


if __name__=="__main__":
    unittest.main()
