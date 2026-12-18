import unittest
from k01_gui_state import PlanIdentity


class GuiIdentityTests(unittest.TestCase):
    def test_repeat_plan_keeps_same_id_even_after_failed_request(self):
        ids = PlanIdentity()
        rt = object()
        first = ids.for_plan(rt)
        self.assertEqual(ids.for_plan(rt), first)
        self.assertEqual(ids.for_check(rt), first)

    def test_new_runtime_never_reuses_old_id(self):
        ids = PlanIdentity()
        a, b = object(), object()
        first = ids.for_plan(a)
        self.assertIsNone(ids.for_check(b))
        self.assertNotEqual(ids.for_plan(b), first)
        self.assertIsNone(ids.for_check(a))

    def test_no_runtime(self):
        ids = PlanIdentity()
        self.assertIsNone(ids.for_check(None))
        with self.assertRaises(ValueError):
            ids.for_plan(None)
