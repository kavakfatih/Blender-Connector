"""K01a pure policy tests; no Blender runtime, sockets, or real geometry."""
import importlib.util
from pathlib import Path
import threading
import unittest
import uuid

spec = importlib.util.spec_from_file_location("write_gate",
    Path(__file__).resolve().parents[1] / "04_Blender_Addon/blender_connector/write_gate.py")
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def uid():
    return str(uuid.uuid4())


class GateTests(unittest.TestCase):
    def setUp(self):
        self.now = 100.0
        self.g = gate.WriteGate(lambda: self.now)
        self.ctx = (uid(), uid(), 0, True)
        self.op = uid()
        self.args = {"name": "K00_Cylinder", "diameter_mm": 100, "height_mm": 20}

    def arm(self):
        self.session = self.g.arm_local(self.ctx)

    def plan(self, **kwargs):
        values = dict(context=self.ctx, session_id=self.session, request_id=self.op,
                      scene_id=self.ctx[0], revision=self.ctx[2], args=self.args)
        values.update(kwargs)
        return self.g.plan(**values)

    def approve(self):
        p = self.plan()
        return self.g.approve_local(self.ctx, self.op, p["payload_hash"])

    def denied(self, code, fn, *args, **kwargs):
        with self.assertRaises(gate.GateError) as e:
            fn(*args, **kwargs)
        self.assertEqual(str(e.exception), code)

    def test_default_disabled_and_unsafe_arm(self):
        self.session = uid()
        self.denied("write_disabled", self.plan)
        self.denied("wrong_scene", self.g.arm_local, (*self.ctx[:3], False))
        self.denied("write_disabled", self.plan)

    def test_local_approval_required_and_single_use(self):
        self.arm()
        p = self.plan()
        self.denied("approval_required", self.g.claim, self.ctx, self.op)
        self.denied("conflict", self.g.approve_local, self.ctx, self.op, "different")
        self.g.approve_local(self.ctx, self.op, p["payload_hash"])
        self.assertTrue(self.g.claim(self.ctx, self.op)["execute"])
        self.assertFalse(self.g.claim(self.ctx, self.op)["execute"])
        self.g.finish_local(self.ctx, self.op, True)
        self.assertEqual(self.g.claim(self.ctx, self.op), {"state": "applied", "execute": False})
        self.denied("invalid_completion", self.g.finish_local, self.ctx, self.op, True)

    def test_plan_replay_conflict_and_copy(self):
        self.arm()
        p = self.plan()
        p["preview"]["diameter_mm"] = 500
        self.assertEqual(self.plan()["preview"]["diameter_mm"], 100)
        self.assertEqual(self.plan(args={**self.args, "diameter_mm": 100.0})["state"], "pending")
        self.denied("conflict", self.plan, args={**self.args, "height_mm": 21})
        self.denied("busy", self.plan, request_id=uid())

    def test_invalid_parameters(self):
        self.arm()
        for value in (True, None, float("nan"), float("inf"), 0, 1001, 10**400, "100"):
            self.denied("invalid_input", self.plan, args={**self.args, "diameter_mm": value})
        for name in ("", "a b", "a\n", "a"*41, "ç"):
            self.denied("invalid_input", self.plan, args={**self.args, "name": name})
        self.denied("invalid_input", self.plan, args={**self.args, "extra": 1})
        self.denied("invalid_input", self.plan, request_id="bad")
        self.denied("wrong_scene", self.plan, session_id=uid())
        self.denied("wrong_scene", self.plan, scene_id=uid())
        self.denied("stale_revision", self.plan, revision=True)
        self.assertEqual(self.plan()["state"], "pending")

    def test_expired_pending_and_approval(self):
        self.arm()
        p = self.plan()
        self.now += 60
        self.denied("approval_required", self.g.approve_local, self.ctx, self.op, p["payload_hash"])
        self.assertEqual(self.g.status(self.ctx, self.op)["state"], "expired")
        self.op = uid()
        self.approve()
        self.now += 60
        self.denied("approval_expired", self.g.claim, self.ctx, self.op)
        self.assertEqual(self.g.status(self.ctx, self.op)["state"], "expired")

    def test_revision_drift(self):
        self.arm()
        self.approve()
        new = (*self.ctx[:2], 1, True)
        self.denied("stale_revision", self.g.claim, new, self.op)
        self.assertEqual(self.g.status(new, self.op)["state"], "stale_revision")

    def test_scene_collection_and_safety_switch_revokes(self):
        for changed in ((uid(), self.ctx[1], 0, True),
                        (self.ctx[0], uid(), 0, True), (*self.ctx[:3], False)):
            self.arm()
            self.approve()
            self.denied("wrong_scene", self.g.claim, changed, self.op)
            self.denied("write_disabled", self.g.claim, self.ctx, self.op)

    def test_stop_and_restart(self):
        self.arm()
        self.approve()
        old = self.session
        self.g.revoke_local()
        self.denied("write_disabled", self.g.claim, self.ctx, self.op)
        self.arm()
        self.assertNotEqual(self.session, old)
        self.denied("wrong_scene", self.plan, session_id=old)
        self.denied("unknown_operation", self.g.claim, self.ctx, self.op)

    def test_unknown_outcome_never_reexecutes(self):
        self.arm()
        self.approve()
        self.g.claim(self.ctx, self.op)
        self.denied("busy", self.plan, request_id=uid())
        self.g.finish_local(self.ctx, self.op, False)
        self.assertEqual(self.g.claim(self.ctx, self.op), {"state": "outcome_unknown", "execute": False})

    def test_unknown_outcome_locks_new_operations_and_rearm(self):
        self.arm()
        self.approve()
        self.g.claim(self.ctx, self.op)
        self.g.finish_local(self.ctx, self.op, False)
        self.denied("outcome_unknown", self.plan, request_id=uid())
        self.g.revoke_local()
        self.denied("outcome_unknown", self.g.arm_local, self.ctx)

    def test_revoke_claimed_locks_same_gate(self):
        self.arm()
        self.approve()
        self.g.claim(self.ctx, self.op)
        self.g.revoke_local()
        self.denied("outcome_unknown", self.g.arm_local, self.ctx)

    def test_pending_view_expires_and_is_copy(self):
        self.arm()
        self.assertIsNone(self.g.pending_local(self.ctx))
        self.plan()
        view = self.g.pending_local(self.ctx)
        view["preview"]["name"] = "other"
        self.assertEqual(self.g.pending_local(self.ctx)["preview"]["name"], self.args["name"])
        self.now += 60
        self.assertIsNone(self.g.pending_local(self.ctx))

    def test_record_cap_retains_old_ids(self):
        self.arm()
        first = self.op
        for i in range(gate.MAX_RECORDS):
            self.approve()
            self.g.claim(self.ctx, self.op)
            self.g.finish_local(self.ctx, self.op, True)
            self.op = uid()
        self.denied("limit_reached", self.plan)
        self.assertFalse(self.g.claim(self.ctx, first)["execute"])

    def test_wrong_thread(self):
        self.arm()
        errors = []
        def worker():
            try:
                self.plan()
            except gate.GateError as exc:
                errors.append(str(exc))
        thread = threading.Thread(target=worker)
        thread.start()
        thread.join()
        self.assertEqual(errors, ["wrong_thread"])
        self.assertEqual(self.plan()["state"], "pending")


if __name__ == "__main__":
    unittest.main()
