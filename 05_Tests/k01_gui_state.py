"""Stable test plan identity per local runtime; no bpy or network."""
import uuid


class PlanIdentity:
    def __init__(self):
        self.runtime = None
        self.operation = None

    def for_plan(self, runtime):
        if runtime is None:
            raise ValueError("no_runtime")
        if self.runtime is not runtime:
            self.runtime = runtime
            self.operation = str(uuid.uuid4())
        return self.operation

    def for_check(self, runtime):
        if runtime is None or self.runtime is not runtime:
            return None
        return self.operation
