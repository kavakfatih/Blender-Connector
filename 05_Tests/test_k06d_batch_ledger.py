"""K06d pure ledger tests; no Blender runtime or transport."""
from dataclasses import replace
import importlib
from pathlib import Path
import sys
import threading
import types
import unittest
import uuid

pkg = types.ModuleType("k06d_batch_test")
pkg.__path__ = [str(Path(__file__).resolve().parents[1] / "04_Blender_Addon" / "blender_connector")]
sys.modules[pkg.__name__] = pkg
ledger = importlib.import_module(pkg.__name__ + ".batch_ledger")
gate = importlib.import_module(pkg.__name__ + ".write_gate")


def uid():
    return str(uuid.uuid4())


class Clock:
    now = 0.0
    def __call__(self):
        return self.now


def box(name="Box"):
    return dict(operation_id=uid(), operation="create_box",
                args=dict(name=name, width_mm=20, depth_mm=30, height_mm=40))


def move():
    op_id = uid()
    return dict(operation_id=op_id, operation="set_translation",
                args=dict(request_id=op_id, object_id=uid(), expected_revision=1,
                          x_mm=20, y_mm=0, z_mm=0))


def context():
    return ledger.Context(uid(), uid(), 0, "a"*64, 0, 0, 0, True)


class BatchTests(unittest.TestCase):
    def setup_batch(self, entries=None):
        self.before = context()
        self.clock = Clock()
        self.entries = entries or [box(), move()]
        self.batch = ledger.BatchLedger(uid(), self.entries, self.before, self.clock)
        self.first = self.entries[0]["operation_id"]
        self.after = replace(self.before, revision=1, state_hash="b"*64,
                             object_count=1, vertex_count=8, face_count=6)

    def prepare(self):
        return self.batch.prepare_local(self.first, self.before, self.after, "c"*64)

    def claim(self):
        h = self.prepare()
        self.batch.approve_local(self.first, h, self.before)
        return self.batch.claim_local(self.first, self.before)

    def states(self):
        return [s["state"] for s in self.batch.status_local()["steps"]]

    def test_sequential_commit_and_replay(self):
        self.setup_batch()
        self.assertTrue(self.claim()["execute"])
        replay = self.batch.claim_local(self.first, self.before)
        self.assertEqual(replay, {"execute": False, "state": "claimed"})
        self.batch.settle_local(self.first, self.after)
        self.assertEqual(self.batch.claim_local(self.first, self.after),
                         {"execute": False, "state": "applied"})
        second = self.entries[1]["operation_id"]
        target = replace(self.after, revision=2, state_hash="d"*64)
        h = self.batch.prepare_local(second, self.after, target, "e"*64)
        self.batch.approve_local(second, h, self.after)
        self.assertTrue(self.batch.claim_local(second, self.after)["execute"])
        self.assertEqual(self.batch.settle_local(second, target)["state"], "applied")
        self.assertEqual(self.states(), ["applied", "applied"])
        self.assertFalse(self.batch.claim_local(second, target)["execute"])

    def test_each_step_requires_exact_approval(self):
        self.setup_batch()
        h = self.prepare()
        with self.assertRaisesRegex(gate.GateError, "approval_required"):
            self.batch.claim_local(self.first, self.before)
        with self.assertRaisesRegex(gate.GateError, "conflict"):
            self.batch.approve_local(self.first, "0"*64, self.before)
        self.batch.approve_local(self.first, h, self.before)
        self.batch.claim_local(self.first, self.before)
        self.batch.settle_local(self.first, self.after)
        with self.assertRaisesRegex(gate.GateError, "approval_required"):
            self.batch.claim_local(self.entries[1]["operation_id"], self.after)

    def test_out_of_order_rejected(self):
        self.setup_batch()
        with self.assertRaisesRegex(gate.GateError, "out_of_order"):
            self.batch.prepare_local(self.entries[1]["operation_id"],
                                     self.before, self.after, "c"*64)
        self.assertEqual(self.states(), ["queued", "queued"])

    def test_input_and_result_are_detached(self):
        self.setup_batch()
        self.entries[0]["args"]["width_mm"] = 99
        payload = self.claim()
        self.assertEqual(payload["payload"]["width_mm"], 20.0)
        payload["payload"]["width_mm"] = 1000
        view = self.batch.status_local()
        view["steps"][0]["state"] = "applied"
        self.assertEqual(self.states(), ["claimed", "queued"])
        self.assertFalse(self.batch.claim_local(self.first, self.before)["execute"])

    def test_expiry_and_revoke_before_claim(self):
        self.setup_batch()
        self.prepare()
        self.clock.now = 60
        self.assertEqual(self.batch.status_local()["state"], "stopped")
        self.assertEqual(self.states(), ["expired", "skipped"])
        with self.assertRaisesRegex(gate.GateError, "batch_closed"):
            self.batch.claim_local(self.first, self.before)
        self.setup_batch()
        h = self.prepare()
        self.batch.approve_local(self.first, h, self.before)
        self.batch.revoke_local()
        self.assertEqual(self.states(), ["rejected", "skipped"])

    def test_revoke_during_claim_locks(self):
        self.setup_batch()
        self.claim()
        self.assertEqual(self.batch.revoke_local()["state"], "outcome_unknown")
        self.assertEqual(self.states(), ["outcome_unknown", "skipped"])
        self.assertFalse(self.batch.claim_local(self.first, self.before)["execute"])
        with self.assertRaisesRegex(gate.GateError, "outcome_unknown"):
            self.batch.settle_local(self.first, self.after)

    def test_post_state_mismatch_locks(self):
        self.setup_batch()
        self.claim()
        with self.assertRaisesRegex(gate.GateError, "outcome_unknown"):
            self.batch.settle_local(self.first, replace(self.after, state_hash="f"*64))
        self.assertEqual(self.states(), ["outcome_unknown", "skipped"])

    def test_context_change_before_and_after_claim(self):
        self.setup_batch()
        h = self.prepare()
        with self.assertRaisesRegex(gate.GateError, "wrong_scene"):
            self.batch.approve_local(self.first, h, replace(self.before, state_hash="f"*64))
        self.assertEqual(self.states(), ["rejected", "skipped"])
        self.setup_batch()
        self.claim()
        with self.assertRaisesRegex(gate.GateError, "outcome_unknown"):
            self.batch.claim_local(self.first, replace(self.before, state_hash="f"*64))
        self.assertEqual(self.states(), ["outcome_unknown", "skipped"])

    def test_rollback_evidence_stops_without_retry(self):
        self.setup_batch()
        self.claim()
        self.assertEqual(self.batch.rollback_local(self.first, self.before)["state"], "stopped")
        self.assertEqual(self.states(), ["rolled_back", "skipped"])
        self.assertFalse(self.batch.claim_local(self.first, self.before)["execute"])
        self.setup_batch()
        self.claim()
        self.batch.settle_local(self.first, self.after)
        second = self.entries[1]["operation_id"]
        target = replace(self.after, revision=2, state_hash="d"*64)
        h = self.batch.prepare_local(second, self.after, target, "e"*64)
        self.batch.approve_local(second, h, self.after)
        self.batch.claim_local(second, self.after)
        self.assertEqual(self.batch.rollback_local(second, self.after)["state"], "partial")
        self.assertEqual(self.states(), ["applied", "rolled_back"])

    def test_unverified_rollback_locks(self):
        self.setup_batch()
        self.claim()
        with self.assertRaisesRegex(gate.GateError, "outcome_unknown"):
            self.batch.rollback_local(self.first, self.after)
        self.assertEqual(self.states(), ["outcome_unknown", "skipped"])

    def test_preview_must_bind_collection_revision_and_counts(self):
        self.setup_batch()
        for invalid in (replace(self.after, collection_id=uid()),
                        replace(self.after, revision=2),
                        replace(self.after, vertex_count=9),
                        replace(self.after, state_hash=self.before.state_hash),
                        replace(self.after, isolated_owned_collection=False)):
            with self.assertRaisesRegex(gate.GateError, "invalid_preview"):
                self.batch.prepare_local(self.first, self.before, invalid, "c"*64)
        self.assertEqual(self.states(), ["queued", "queued"])

    def test_limits_and_exact_allowlist(self):
        base = context()
        for entries in ([box(str(i)) for i in range(9)], [box("A"), box("A")],
                        [dict(operation_id=uid(), operation="execute_python", args={})],
                        [dict(operation_id=uid(), operation="set_translation",
                              args=move()["args"])]):
            with self.assertRaises(gate.GateError):
                ledger.BatchLedger(uid(), entries, base)
        spheres = [dict(operation_id=uid(), operation="create_uv_sphere",
                        args=dict(name="S"+str(i), diameter_mm=50)) for i in range(5)]
        with self.assertRaisesRegex(gate.GateError, "limit_reached"):
            ledger.BatchLedger(uid(), spheres, base)
        with self.assertRaisesRegex(gate.GateError, "invalid_batch"):
            ledger.BatchLedger(uid(), [box()], replace(base, isolated_owned_collection=False))

    def test_claim_timeout_and_clock_rollback_lock(self):
        self.setup_batch()
        self.claim()
        self.clock.now = 60
        self.assertEqual(self.batch.status_local()["state"], "outcome_unknown")
        self.setup_batch()
        self.claim()
        self.clock.now = -1
        self.assertEqual(self.batch.status_local()["state"], "outcome_unknown")

    def test_thread_guard(self):
        self.setup_batch()
        errors = []
        def worker():
            try:
                self.batch.status_local()
            except gate.GateError as exc:
                errors.append(str(exc))
        thread = threading.Thread(target=worker)
        thread.start()
        thread.join()
        self.assertEqual(errors, ["wrong_thread"])


if __name__ == "__main__":
    unittest.main()
