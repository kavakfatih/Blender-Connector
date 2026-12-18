"""K01b experimental Blender host. Not registered by the v0.0.7 add-on.

No geometry, file IO, or remote arm/approve. Caller must be a trusted local
UI/operator. Empty pilot only; K02 must extend ownership and revision tracking.
"""
import threading
import uuid
from .write_gate import WriteGate, GateError, fail


class PilotHost:
    SCENE_NAME = "BC_K01_Pilot"
    COLLECTION_NAME = "BC_K01_Owned"

    def __init__(self, bpy):
        if threading.current_thread() is not threading.main_thread():
            fail("wrong_thread")
        self.bpy = bpy
        self.gate = WriteGate()
        self.binding = None
        self.session = None

    def _thread(self):
        if threading.current_thread() is not threading.main_thread():
            fail("wrong_thread")

    def _window(self):
        b = self.bpy
        windows = list(b.context.window_manager.windows)
        if b.data.filepath or len(windows) != 1 or b.context.window is None:
            fail("wrong_scene")
        if windows[0].as_pointer() != b.context.window.as_pointer():
            fail("wrong_scene")
        return windows[0]

    def create_local(self):
        """Explicit local action only: create an empty dedicated pilot scene."""
        self._thread()
        if self.binding is not None:
            fail("already_enabled")
        window = self._window()
        # No existing scene or object is edited. No automatic cleanup/deletion.
        scene = self.bpy.data.scenes.new(self.SCENE_NAME)
        collection = self.bpy.data.collections.new(self.COLLECTION_NAME)
        scene.collection.children.link(collection)
        scene.unit_settings.system = "METRIC"
        scene.unit_settings.scale_length = 1.0
        window.scene = scene
        self.binding = (scene.as_pointer(), collection.as_pointer(),
                        window.as_pointer(), str(uuid.uuid4()), str(uuid.uuid4()))
        try:
            self.session = self.gate.arm_local(self._context())
        except Exception:
            self.revoke_local()
            raise
        return self.session

    def revoke_local(self, *_):
        self._thread()
        self.gate.revoke_local()
        self.binding = self.session = None

    def _context(self):
        self._thread()
        if self.binding is None:
            fail("write_disabled")
        sp, cp, wp, sid, cid = self.binding
        try:
            window = self._window()
            scene = window.scene
            children = list(scene.collection.children)
            safe = (window.as_pointer() == wp and scene.as_pointer() == sp
                    and self.bpy.context.scene.as_pointer() == sp
                    and len(children) == 1 and children[0].as_pointer() == cp
                    and not len(scene.objects) and not len(children[0].children)
                    and scene.unit_settings.system == "METRIC"
                    and scene.unit_settings.scale_length == 1.0)
        except (GateError, AttributeError, ReferenceError, RuntimeError):
            safe = False
        if not safe:
            self.revoke_local()
            fail("wrong_scene")
        # K01 has no mutations: any object or topology change invalidates
        # the entire session rather than attempting a geometry revision.
        return (sid, cid, 0, True)

    def validate_local(self):
        self._context()

    def status(self):
        sid, _, revision, _ = self._context()
        return {"session_id": self.session, "scene_id": sid, "revision": revision}

    def plan(self, args):
        if type(args) is not dict or set(args) != {
                "session_id", "request_id", "scene_id", "revision",
                "name", "diameter_mm", "height_mm"}:
            fail("invalid_input")
        return self.gate.plan(self._context(), args["session_id"], args["request_id"],
                              args["scene_id"], args["revision"],
                              {k: args[k] for k in ("name", "diameter_mm", "height_mm")})

    def operation_status(self, operation_id):
        return self.gate.status(self._context(), operation_id)

    def pending_local(self):
        return self.gate.pending_local(self._context())

    def approve_local(self, operation_id, displayed_hash):
        return self.gate.approve_local(self._context(), operation_id, displayed_hash)

    def apply(self, operation_id):
        # K01 never consumes approval or mutates geometry. K02 owns that step.
        self.operation_status(operation_id)
        fail("apply_not_available")
