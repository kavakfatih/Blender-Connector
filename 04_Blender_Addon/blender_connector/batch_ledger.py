"""K06d offline sequential batch ledger.

Trusted local host only. No bpy, MCP, transport, callbacks, or geometry writes.
A future host must derive every Context and preview digest from real isolated
Blender state, verify ownership, display the exact preview and execute/measure
the claimed operation. Hashes here bind evidence, not authenticate its source.
"""
from dataclasses import asdict, dataclass
import math
import re
import threading
import time
import uuid

from .modeling_registry import REGISTRY, validate_payload
from .primitive_geometry import generate_mesh
from .transform_planner import TRANSFORM_REGISTRY, validate_transform_payload
from .write_gate import digest, fail, uuid4_text

MAX_STEPS = 8
MAX_OBJECTS = 8
MAX_VERTICES = 2048
MAX_FACES = 2048
MAX_REVISION = 2147483647
SESSION_TTL = 900.0
APPROVAL_TTL = 60.0
HASH_PATTERN = re.compile(r"^[0-9a-f]{64}$")


@dataclass(frozen=True)
class Context:
    scene_id: str
    collection_id: str
    revision: int
    state_hash: str
    object_count: int
    vertex_count: int
    face_count: int
    isolated_owned_collection: bool


@dataclass(frozen=True)
class Step:
    operation_id: str
    operation: str
    payload_json: str
    delta_objects: int
    delta_vertices: int
    delta_faces: int


def _is_hash(value):
    return type(value) is str and HASH_PATTERN.fullmatch(value) is not None


def _context_valid(ctx):
    return (type(ctx) is Context and uuid4_text(ctx.scene_id)
            and uuid4_text(ctx.collection_id) and _is_hash(ctx.state_hash)
            and type(ctx.revision) is int and 0 <= ctx.revision <= MAX_REVISION
            and ctx.isolated_owned_collection is True
            and all(type(value) is int and 0 <= value <= limit
                    for value, limit in ((ctx.object_count, MAX_OBJECTS),
                                         (ctx.vertex_count, MAX_VERTICES),
                                         (ctx.face_count, MAX_FACES)))
            and ((ctx.object_count == 0) == (ctx.vertex_count == 0))
            and ((ctx.object_count == 0) == (ctx.face_count == 0)))


def _build_steps(entries, start, allow_appearance=False):
    import json
    if type(entries) not in (list, tuple) or not 1 <= len(entries) <= MAX_STEPS:
        fail("invalid_batch")
    seen = set()
    names = set()
    steps = []
    counts = [start.object_count, start.vertex_count, start.face_count]
    if start.revision + len(entries) > MAX_REVISION:
        fail("limit_reached")
    for entry in entries:
        if type(entry) is not dict or set(entry) != {"operation_id", "operation", "args"}:
            fail("invalid_batch")
        op_id, op, args = entry["operation_id"], entry["operation"], entry["args"]
        if not uuid4_text(op_id) or op_id in seen or type(op) is not str:
            fail("invalid_batch")
        seen.add(op_id)
        if op in REGISTRY:
            normalized = validate_payload(op, args)
            name = normalized["name"]
            if name in names:
                fail("name_collision")
            names.add(name)
            mesh = generate_mesh(op, args)
            delta = (1, len(mesh.vertices), len(mesh.faces))
        elif op in TRANSFORM_REGISTRY:
            normalized = validate_transform_payload(op, args)
            if normalized["request_id"] != op_id:
                fail("conflict")
            delta = (0, 0, 0)
        elif allow_appearance:
            # Separate trusted local host opt-in; no runtime or remote catalog.
            from .appearance_planner import REGISTRY as APPEARANCE_REGISTRY, validate_payload as validate_appearance
            if op not in APPEARANCE_REGISTRY:
                fail("unknown_operation")
            normalized = validate_appearance(op, args)
            if normalized["request_id"] != op_id:
                fail("conflict")
            # Base mesh counts stay unchanged. The appearance host must reserve
            # and verify aggregate evaluated geometry separately.
            delta = (0, 0, 0)
        else:
            fail("unknown_operation")
        counts = [a + b for a, b in zip(counts, delta)]
        if any(a > b for a, b in zip(counts, (MAX_OBJECTS, MAX_VERTICES, MAX_FACES))):
            fail("limit_reached")
        steps.append(Step(op_id, op, json.dumps(normalized, sort_keys=True,
                          separators=(",", ":"), allow_nan=False), *delta))
    return tuple(steps)


class BatchLedger:
    """One bounded batch per local session; terminal states cannot be rearmed."""
    def __init__(self, batch_id, entries, context, clock=time.monotonic, *, allow_appearance=False):
        if threading.current_thread() is not threading.main_thread():
            fail("wrong_thread")
        if not uuid4_text(batch_id) or not _context_valid(context):
            fail("invalid_batch")
        if type(allow_appearance) is not bool:
            fail("invalid_batch")
        self._steps = _build_steps(entries, context, allow_appearance)
        self._clock = clock
        now = clock()
        if not math.isfinite(now):
            fail("invalid_clock")
        self._last_time = now
        self._expires = now + SESSION_TTL
        self._session_id = str(uuid.uuid4())
        self._batch_id = batch_id
        self._batch_hash = digest({"session_id": self._session_id,
                                   "batch_id": batch_id, "initial": asdict(context),
                                   "steps": [asdict(step) for step in self._steps]})
        self._current = context
        self._records = [{"state": "queued", "approval_hash": None,
                          "preview_hash": None, "target": None, "deadline": None}
                         for _ in self._steps]
        self._index = 0
        self._state = "open"
        self._reason = None

    def _thread(self):
        if threading.current_thread() is not threading.main_thread():
            fail("wrong_thread")

    def _stop(self, reason):
        if self._state != "open":
            return
        record = self._records[self._index]
        if record["state"] == "claimed":
            record["state"] = "outcome_unknown"
            self._state = "outcome_unknown"
        else:
            if record["state"] not in ("rolled_back", "expired"):
                record["state"] = "rejected"
            self._state = "partial" if self._index else "stopped"
        for later in self._records[self._index + 1:]:
            later["state"] = "skipped"
        self._reason = reason

    def _tick(self):
        self._thread()
        if self._state != "open":
            return
        now = self._clock()
        if not math.isfinite(now) or now < self._last_time:
            self._stop("invalid_clock")
            return
        self._last_time = now
        record = self._records[self._index]
        if now >= self._expires:
            self._stop("session_expired")
        elif record["deadline"] is not None and now >= record["deadline"]:
            if record["state"] != "claimed":
                record["state"] = "expired"
            self._stop("approval_expired")

    def _live(self, context=None, check_context=True):
        self._tick()
        if self._state != "open":
            fail("outcome_unknown" if self._state == "outcome_unknown" else "batch_closed")
        if check_context and (not _context_valid(context) or context != self._current):
            self._stop("context_changed")
            fail("outcome_unknown" if self._state == "outcome_unknown" else "wrong_scene")

    def _at(self, operation_id):
        if not uuid4_text(operation_id):
            fail("invalid_input")
        for index, step in enumerate(self._steps):
            if step.operation_id == operation_id:
                return index
        fail("unknown_operation")

    def _next(self, operation_id):
        index = self._at(operation_id)
        if index != self._index:
            fail("out_of_order")
        return self._steps[index], self._records[index]

    def status_local(self):
        """Detached local-only reconciliation view; never returns executable payload."""
        self._tick()
        return {"session_id": self._session_id, "batch_id": self._batch_id,
                "batch_hash": self._batch_hash, "state": self._state,
                "reason": self._reason, "revision": self._current.revision,
                "steps": [{"operation_id": step.operation_id,
                           "operation": step.operation, "state": record["state"],
                           "approval_hash": record["approval_hash"]}
                          for step, record in zip(self._steps, self._records)]}

    def prepare_local(self, operation_id, context, target, preview_hash):
        """Trusted host supplies exact preview and predicted post-state evidence."""
        self._live(context)
        step, record = self._next(operation_id)
        if record["state"] != "queued":
            fail("conflict")
        if (not _is_hash(preview_hash) or not _context_valid(target)
                or target.scene_id != context.scene_id
                or target.collection_id != context.collection_id
                or target.revision != context.revision + 1
                or target.state_hash == context.state_hash
                or target.object_count != context.object_count + step.delta_objects
                or target.vertex_count != context.vertex_count + step.delta_vertices
                or target.face_count != context.face_count + step.delta_faces):
            fail("invalid_preview")
        record["approval_hash"] = digest({
            "batch_hash": self._batch_hash, "step": asdict(step),
            "before": asdict(context), "target": asdict(target),
            "preview_hash": preview_hash,
        })
        record["preview_hash"] = preview_hash
        record["target"] = target
        record["state"] = "pending"
        record["deadline"] = min(self._expires, self._last_time + APPROVAL_TTL)
        return record["approval_hash"]

    def approve_local(self, operation_id, displayed_hash, context):
        """Must be invoked only by the future trusted local approval UI."""
        self._live(context)
        _, record = self._next(operation_id)
        if record["state"] != "pending":
            fail("approval_required")
        if type(displayed_hash) is not str or displayed_hash != record["approval_hash"]:
            fail("conflict")
        record["state"] = "approved"
        record["deadline"] = min(self._expires, self._last_time + APPROVAL_TTL)

    def claim_local(self, operation_id, context):
        """Consume the approval before mutation. Replay never returns a payload."""
        import json
        self._thread()
        self._tick()
        index = self._at(operation_id)
        record = self._records[index]
        if record["state"] in ("applied", "claimed", "outcome_unknown", "rolled_back"):
            if self._state == "open":
                self._live(context)
            return {"execute": False, "state": record["state"]}
        self._live(context)
        step, record = self._next(operation_id)
        if record["state"] != "approved":
            fail("approval_required")
        record["state"] = "claimed"
        # The approved step has a fresh bounded execution window. The future
        # host must also enforce its own shorter cooperative execution deadline.
        record["deadline"] = min(self._expires, self._last_time + APPROVAL_TTL)
        return {"execute": True, "state": "claimed",
                "payload": json.loads(step.payload_json),
                "approval_hash": record["approval_hash"],
                "preview_hash": record["preview_hash"]}

    def settle_local(self, operation_id, actual):
        """Commit only an exact host-verified post-state. Otherwise lock."""
        self._live(check_context=False)
        _, record = self._next(operation_id)
        if record["state"] != "claimed":
            fail("invalid_completion")
        if not _context_valid(actual) or actual != record["target"]:
            self._stop("commit_mismatch")
            fail("outcome_unknown")
        record["state"] = "applied"
        record["deadline"] = None
        self._current = actual
        self._index += 1
        if self._index == len(self._steps):
            self._state = "applied"
        return self.status_local()

    def rollback_local(self, operation_id, actual):
        """Record a verified compensation of the current step, not a rollback API."""
        self._live(check_context=False)
        _, record = self._next(operation_id)
        if record["state"] != "claimed":
            fail("invalid_completion")
        if not _context_valid(actual) or actual != self._current:
            self._stop("rollback_unverified")
            fail("outcome_unknown")
        record["state"] = "rolled_back"
        self._stop("rollback_verified")
        return self.status_local()

    def revoke_local(self):
        self._tick()
        self._stop("revoked")
        return self.status_local()
