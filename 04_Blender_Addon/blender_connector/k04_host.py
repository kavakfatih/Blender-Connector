"""Separate K04 synthetic GUI/headless lifecycle candidate; never auto-register."""
import sys
from .k02_host import K02Host
from .write_gate import fail


class K04Host(K02Host):
    SCENE_NAME = "BC_K04_Pilot"
    COLLECTION_NAME = "BC_K04_Owned"

    @staticmethod
    def _check_mode(bpy):
        # GUI acceptance must start in a fresh factory process, never a user file.
        if "--factory-startup" not in sys.argv or "--disable-autoexec" not in sys.argv:
            fail("factory_startup_required")
        if bpy.data.filepath:
            fail("wrong_scene")

    def result_local(self):
        if self._result is None:
            return None
        return self.operation_status(self._result["operation_id"])["result"]
