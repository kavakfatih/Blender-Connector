"""K04 dedicated local UI candidate. Explicit registration, no tunnel pairing yet."""
import bpy
from bpy.app.handlers import persistent
from .k04_host import K04Host
from .write_gate import GateError, digest
from .write_transport import CandidateTransport


class LocalRuntime:
    def __init__(self):
        self.host = K04Host(bpy)
        self.transport = CandidateTransport(self.host)
        self.owner = object()
        self.start_phase = "initial"

    def start(self):
        if self.transport.server is not None:
            raise RuntimeError("already_running")
        from . import _bridge, pilot_ui
        if not _launch_valid or not _registered:
            raise RuntimeError("fresh_factory_process_required")
        if _bridge.running or pilot_ui._registered:
            raise RuntimeError("stop_read_only_first")
        try:
            # A stopped runtime may still have a scheduled timer until its
            # next tick. Remove it before registering the new session.
            if bpy.app.timers.is_registered(_tick):
                bpy.app.timers.unregister(_tick)
            self.start_phase = "scene_binding"
            self.host.create_local()
            self.start_phase = "listener"
            self.transport.start()
            self.start_phase = "scene_subscription"
            bpy.msgbus.subscribe_rna(key=(bpy.types.Window, "scene"), owner=self.owner,
                                     args=(self,), notify=_scene_changed)
            self.start_phase = "timer"
            bpy.app.timers.register(_tick, first_interval=0.05, persistent=False)
        except Exception:
            self.stop()
            raise

    def stop(self, *_):
        try:
            bpy.msgbus.clear_by_owner(self.owner)
        finally:
            self.transport.stop()

    def tick(self):
        if not self.transport.server:
            return None
        try:
            self.transport.poll()
        except Exception:
            self.stop()
            return None
        if not self.transport.server:
            self.stop()
            return None
        return 0.05

    def pending(self):
        if not self.transport.server:
            return None
        self.transport.require_active()
        return self.host.pending_local()

    def approve(self, session, operation, fingerprint):
        self.transport.require_active()
        if session != self.host.session:
            raise GateError("wrong_scene")
        return self.host.approve_local(operation, fingerprint)

    def approve_preview(self, session, operation, fingerprint, preview):
        self.transport.require_active()
        current = self.host.pending_local()
        if (session != self.host.session or not current or current["state"] != "pending"
                or operation != current["operation_id"] or preview != current["preview"]
                or fingerprint != current["payload_hash"] or digest(preview) != fingerprint):
            raise GateError("conflict")
        return self.host.approve_local(operation, fingerprint)


_runtime = None
_registered = False
_launch_valid = False


def _scene_changed(runtime):
    # Blender RNA message bus expects a Python function, not a bound method.
    # Scope delayed notifications to their original runtime.
    runtime.stop()


def _tick():
    return _runtime.tick() if _runtime else None


@persistent
def _revoke_on_event(*_):
    if _runtime:
        _runtime.stop()


@persistent
def _revoke_on_load(*_):
    global _launch_valid
    _launch_valid = False
    _revoke_on_event()


def _handlers():
    return (bpy.app.handlers.save_pre, bpy.app.handlers.undo_pre, bpy.app.handlers.redo_pre)


def start_local():
    global _runtime
    if _runtime and _runtime.transport.server:
        raise RuntimeError("already_running")
    _runtime = LocalRuntime()
    _runtime.start()
    return _runtime


class BC_K04_OT_start(bpy.types.Operator):
    bl_idname = "connector.k04_start"
    bl_label = "Start empty synthetic K04 pilot"
    bl_description = "Create a new empty synthetic scene; no existing object changes"

    def invoke(self, context, event):
        self._invoked = True
        return context.window_manager.invoke_confirm(self, event)

    def execute(self, context):
        if not getattr(self, "_invoked", False):
            return {"CANCELLED"}
        self._invoked = False
        try:
            start_local()
        except Exception as exc:
            phase = _runtime.start_phase if _runtime else "initial"
            code = str(exc) if isinstance(exc, GateError) else type(exc).__name__
            self.report({"ERROR"}, f"K04 start refused ({phase}: {code})")
            return {"CANCELLED"}
        return {"FINISHED"}


class BC_K04_OT_stop(bpy.types.Operator):
    bl_idname = "connector.k04_stop"
    bl_label = "Stop and revoke K04"

    def execute(self, context):
        _revoke_on_event()
        if bpy.app.timers.is_registered(_tick):
            bpy.app.timers.unregister(_tick)
        return {"FINISHED"}


class BC_K04_OT_approve(bpy.types.Operator):
    bl_idname = "connector.k04_approve"
    bl_label = "Approve this single plan (60 seconds)"
    # Values captured before opening the local confirmation dialog. Do not
    # refresh them in execute; a changed plan/session must fail instead.
    session: bpy.props.StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    operation: bpy.props.StringProperty(options={"HIDDEN", "SKIP_SAVE"})
    fingerprint: bpy.props.StringProperty(options={"HIDDEN", "SKIP_SAVE"})

    def invoke(self, context, event):
        try:
            plan = _runtime.pending()
            result = _runtime.host.result_local() if _runtime else None
            if not plan or plan["state"] != "pending":
                return {"CANCELLED"}
            self.session = _runtime.host.session
            self.operation = plan["operation_id"]
            self.fingerprint = plan["payload_hash"]
            self._preview = dict(plan["preview"])
            return context.window_manager.invoke_props_dialog(self, width=420)
        except Exception:
            return {"CANCELLED"}

    def draw(self, context):
        preview = getattr(self, "_preview", None)
        if not preview:
            self.layout.label(text="No valid preview", icon="ERROR")
            return
        self.layout.label(text="Synthetic pilot / create one cylinder")
        self.layout.label(text="Name: " + preview["name"])
        self.layout.label(text=f'Diameter: {preview["diameter_mm"]} mm')
        self.layout.label(text=f'Height: {preview["height_mm"]} mm')
        self.layout.label(text="Allow exactly one subsequent apply within 60 s.")
        self.layout.label(text="Confirm only this operation.")

    def execute(self, context):
        if not getattr(self, "_preview", None):
            return {"CANCELLED"}
        try:
            if not _runtime:
                return {"CANCELLED"}
            _runtime.approve_preview(self.session, self.operation, self.fingerprint, self._preview)
        except Exception:
            self.report({"WARNING"}, "Plan expired, changed or unavailable")
            return {"CANCELLED"}
        self._preview = None
        return {"FINISHED"}

    def cancel(self, context):
        # Cancellation denies this session instead of leaving the preview armed.
        if (getattr(self, "_preview", None) and _runtime
                and self.session == _runtime.host.session):
            _runtime.stop()
        self._preview = None


class BC_K04_OT_frame(bpy.types.Operator):
    bl_idname = "connector.k04_frame"
    bl_label = "Frame synthetic cylinder"

    def execute(self, context):
        try:
            _runtime.transport.require_active()
            if not _runtime.host.result_local() or context.area.type != "VIEW_3D":
                return {"CANCELLED"}
            region = context.space_data.region_3d
            region.view_location = (0, 0, 0)
            region.view_distance = 0.25
            return {"FINISHED"}
        except Exception:
            return {"CANCELLED"}


class BC_K04_PT_panel(bpy.types.Panel):
    bl_idname = "BC_K04_PT_panel"
    bl_label = "Connector | K04 security pilot"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Connector"

    def draw(self, context):
        layout = self.layout
        layout.label(text="Experimental / synthetic cylinder only")
        if not _runtime or not _runtime.transport.server:
            if _launch_valid:
                layout.operator("connector.k04_start")
            else:
                layout.label(text="Restart dedicated factory Blender")
            return
        layout.operator("connector.k04_stop")
        layout.label(text="Session: max 15 min | approval: 60 sec")
        try:
            plan = _runtime.pending()
        except Exception:
            layout.label(text="Context invalid; revoking", icon="ERROR")
            return
        if result:
            layout.label(text="Applied: " + result["name"])
            layout.label(text="Measured mm: " + " x ".join(str(v) for v in result["measured_mm"]))
            layout.operator("connector.k04_frame")
            return
        if not plan:
            layout.label(text="No pending operation")
            return
        p = plan["preview"]
        layout.label(text=plan["state"])
        layout.label(text=p["name"])
        layout.label(text=f'Diameter: {p["diameter_mm"]} mm')
        layout.label(text=f'Height: {p["height_mm"]} mm')
        if plan["state"] == "pending":
            layout.operator("connector.k04_approve")


_CLASSES = (BC_K04_OT_start, BC_K04_OT_stop, BC_K04_OT_approve, BC_K04_OT_frame, BC_K04_PT_panel)


def register_candidate():
    global _registered, _launch_valid
    K04Host._check_mode(bpy)
    if _registered:
        raise RuntimeError("already_registered")
    done = []
    try:
        for cls in _CLASSES:
            bpy.utils.register_class(cls)
            done.append(cls)
        for handlers in _handlers():
            handlers.append(_revoke_on_event)
        bpy.app.handlers.load_pre.append(_revoke_on_load)
    except Exception:
        if _revoke_on_load in bpy.app.handlers.load_pre:
            bpy.app.handlers.load_pre.remove(_revoke_on_load)
        for handlers in _handlers():
            if _revoke_on_event in handlers:
                handlers.remove(_revoke_on_event)
        for cls in reversed(done):
            bpy.utils.unregister_class(cls)
        raise
    _registered = _launch_valid = True


def unregister_candidate():
    global _registered, _runtime, _launch_valid
    _launch_valid = False
    _revoke_on_event()
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
    for handlers in _handlers():
        if _revoke_on_event in handlers:
            handlers.remove(_revoke_on_event)
    if _revoke_on_load in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(_revoke_on_load)
    if _registered:
        for cls in reversed(_CLASSES):
            bpy.utils.unregister_class(cls)
    _runtime = None
    _registered = False
