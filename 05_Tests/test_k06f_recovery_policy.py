"""K06f1 pure recovery decision tests."""
from dataclasses import replace
import importlib
from pathlib import Path
import sys
import types
import unittest
import uuid

ROOT=Path(__file__).resolve().parents[1]/"04_Blender_Addon"/"blender_connector"
pkg=types.ModuleType("k06f_recovery_candidate")
pkg.__path__=[str(ROOT)]
sys.modules[pkg.__name__]=pkg
policy=importlib.import_module(pkg.__name__+".recovery_policy")
ledger=importlib.import_module(pkg.__name__+".batch_ledger")


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.before=ledger.Context(str(uuid.uuid4()),str(uuid.uuid4()),1,"a"*64,1,8,6,True)
        self.target=replace(self.before,revision=2,state_hash="b"*64)

    def decide(self, actual, **kwargs):
        flags=dict(claim_open=True,within_deadline=True,
                   inventory_before_equal=True,inventory_target_equal=True)
        flags.update(kwargs)
        return policy.choose_recovery(self.before,self.target,actual,**flags)

    def test_exact_prestate(self):
        self.assertEqual(self.decide(self.before),policy.RESTORE_UNCHANGED)

    def test_exact_target(self):
        self.assertEqual(self.decide(self.target),policy.COMPENSATE_EXACT_TARGET)

    def test_unknown_geometry_or_revision(self):
        for ctx in (replace(self.target,state_hash="c"*64),replace(self.target,revision=3),
                    replace(self.target,object_count=2),None):
            self.assertEqual(self.decide(ctx),policy.LOCK_UNKNOWN)

    def test_inventory_difference(self):
        self.assertEqual(self.decide(self.before,inventory_before_equal=False),policy.LOCK_UNKNOWN)
        self.assertEqual(self.decide(self.target,inventory_target_equal=False),policy.LOCK_UNKNOWN)

    def test_claim_and_deadline(self):
        for flag in ("claim_open","within_deadline"):
            self.assertEqual(self.decide(self.target,**{flag:False}),policy.LOCK_UNKNOWN)
            self.assertEqual(self.decide(self.target,**{flag:1}),policy.LOCK_UNKNOWN)

    def test_mismatched_scene_or_target(self):
        for target in (replace(self.target,scene_id=str(uuid.uuid4())),
                       replace(self.target,collection_id=str(uuid.uuid4())),
                       replace(self.target,revision=3),
                       replace(self.target,state_hash=self.before.state_hash)):
            self.assertEqual(policy.choose_recovery(self.before,target,target,
                claim_open=True,within_deadline=True,inventory_before_equal=False,
                inventory_target_equal=True),policy.LOCK_UNKNOWN)


if __name__=="__main__":
    unittest.main()
