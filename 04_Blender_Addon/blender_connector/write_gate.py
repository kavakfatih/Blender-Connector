"""K01a isolated main-thread authorization policy; NOT connected to bpy or HTTP.

All context arguments must come from the trusted local host, never a remote
request. A local UI must bind a dedicated synthetic scene and collection before
arming and display the exact plan before calling approve_local. This module
does not itself prove that the supplied scene is synthetic.
"""
import hashlib
import json
import math
import re
import threading
import time
import uuid

MAX_RECORDS = 128
TTL = 60.0
UUID_PATTERN = r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"


class GateError(Exception):
    """Fixed public error code; never includes caller data."""


def fail(code):
    raise GateError(code)


def uuid4_text(value):
    return type(value) is str and re.fullmatch(UUID_PATTERN, value) is not None


def cylinder_payload(args):
    if type(args) is not dict or set(args) != {"name", "diameter_mm", "height_mm"}:
        fail("invalid_input")
    name = args["name"]
    if type(name) is not str or not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", name):
        fail("invalid_input")
    values = {}
    for key in ("diameter_mm", "height_mm"):
        value = args[key]
        # Compare bounds before converting arbitrary-sized integers to float.
        if type(value) not in (int, float) or not 1 <= value <= 1000 or not math.isfinite(value):
            fail("invalid_input")
        values[key] = float(value)
    return {"name": name, **values}


def digest(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                                     allow_nan=False).encode("ascii")).hexdigest()


class WriteGate:
    """One pending/claimed operation, no callable geometry or approval endpoint."""
    def __init__(self, clock=time.monotonic):
        self._owner = threading.current_thread()
        self._clock = clock
        self._binding = None
        self._session = None
        self._active = None
        self._records = {}
        self._locked = False

    def _thread(self):
        if threading.current_thread() is not self._owner:
            fail("wrong_thread")

    @staticmethod
    def _valid_context(context):
        # Trusted host context tuple: (scene_id, collection_id, revision, safe).
        return (type(context) is tuple and len(context) == 4 and
                uuid4_text(context[0]) and uuid4_text(context[1]) and
                type(context[2]) is int and context[2] >= 0 and context[3] is True)

    def arm_local(self, context):
        self._thread()
        if self._locked:
            fail("outcome_unknown")
        if self._binding is not None:
            fail("already_enabled")
        if not self._valid_context(context):
            fail("wrong_scene")
        self._binding = context[:2]
        self._session = str(uuid.uuid4())
        self._records = {}
        self._active = None
        return self._session

    def revoke_local(self):
        self._thread()
        if self._active is not None:
            record = self._records[self._active]
            if record["state"] == "claimed":
                self._locked = True
            record["state"] = "outcome_unknown" if record["state"] == "claimed" else "rejected"
        self._active = None
        self._binding = None
        self._session = None

    def _check(self, context):
        self._thread()
        if self._binding is None:
            fail("write_disabled")
        if not self._valid_context(context) or context[:2] != self._binding:
            self.revoke_local()
            fail("wrong_scene")
        if self._active is not None:
            record = self._records[self._active]
            # Revision may legitimately change after the claimed geometry
            # operation; only the trusted local completion path can settle it.
            if record["state"] != "claimed":
                if record["revision"] != context[2]:
                    record["state"] = "stale_revision"
                    self._active = None
                elif self._clock() >= record["deadline"]:
                    record["state"] = "expired"
                    self._active = None

    @staticmethod
    def _view(record):
        return {"operation_id": record["id"], "state": record["state"],
                "preview": dict(record["payload"]), "payload_hash": record["hash"],
                "revision": record["revision"]}

    def plan(self, context, session_id, request_id, scene_id, revision, args):
        self._check(context)
        if not uuid4_text(request_id) or not uuid4_text(session_id) or not uuid4_text(scene_id):
            fail("invalid_input")
        if session_id != self._session or scene_id != self._binding[0]:
            fail("wrong_scene")
        if type(revision) is not int or revision != context[2]:
            fail("stale_revision")
        payload = cylinder_payload(args)
        fingerprint = digest(payload)
        if request_id in self._records:
            old = self._records[request_id]
            if old["hash"] != fingerprint or old["revision"] != revision:
                fail("conflict")
            return self._view(old)
        if self._locked:
            fail("outcome_unknown")
        if self._active is not None:
            fail("busy")
        if len(self._records) >= MAX_RECORDS:
            fail("limit_reached")
        record = {"id": request_id, "payload": payload, "hash": fingerprint,
                  "revision": revision, "state": "pending",
                  "deadline": self._clock() + TTL}
        self._records[request_id] = record
        self._active = request_id
        return self._view(record)

    def _record(self, operation_id):
        if not uuid4_text(operation_id):
            fail("invalid_input")
        if operation_id not in self._records:
            fail("unknown_operation")
        return self._records[operation_id]

    def status(self, context, operation_id):
        self._check(context)
        return self._view(self._record(operation_id))

    def pending_local(self, context):
        """Trusted UI view; expiry and context checks precede display."""
        self._check(context)
        return self._view(self._records[self._active]) if self._active is not None else None

    def approve_local(self, context, operation_id, displayed_hash):
        self._check(context)
        record = self._record(operation_id)
        if record["state"] != "pending" or self._active != operation_id:
            fail("approval_required")
        if type(displayed_hash) is not str or displayed_hash != record["hash"]:
            fail("conflict")
        record["state"] = "approved"
        record["deadline"] = self._clock() + TTL
        return self._view(record)

    def claim(self, context, operation_id):
        """Consume approval BEFORE geometry. Never returns payload for a replay."""
        self._check(context)
        record = self._record(operation_id)
        state = record["state"]
        if state in ("applied", "outcome_unknown", "claimed"):
            return {"state": state, "execute": False}
        if state == "expired":
            fail("approval_expired")
        if state == "stale_revision":
            fail("stale_revision")
        if state != "approved" or self._active != operation_id:
            fail("approval_required")
        record["state"] = "claimed"
        return {"state": "claimed", "execute": True, "payload": dict(record["payload"])}

    def finish_local(self, context, operation_id, success):
        """Only the local geometry host may settle a consumed operation."""
        self._check(context)
        record = self._record(operation_id)
        if self._active != operation_id or record["state"] != "claimed" or type(success) is not bool:
            fail("invalid_completion")
        record["state"] = "applied" if success else "outcome_unknown"
        if not success:
            self._locked = True
        self._active = None
        return self._view(record)
