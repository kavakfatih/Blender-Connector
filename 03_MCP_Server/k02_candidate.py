"""Offline K02 typed MCP contract. No executable, environment binding or registration.

Only an explicitly injected K02Client can enable this candidate in test code.
The existing K01 entrypoint never imports this module.
"""
import copy
import math
from write_client import WriteClient, ClientError, uid, rev
from write_adapter import Adapter, tool, ID
from write_probe import result

APPLY = tool("blender_apply_operation",
             "Apply one locally approved synthetic cylinder operation; reconcile uncertain results by operation status.",
             {"operation_id": ID}, False)
# Conservative until K02/K04 acceptance, independent of actual UUID replay.
APPLY["annotations"]["destructiveHint"] = True
FAILURES = frozenset(("name_collision", "geometry_invalid", "execution_timeout", "outcome_unknown"))


class K02Client(WriteClient):
    _routes = WriteClient._routes | {"apply"}
    _errors = WriteClient._errors | FAILURES | {"single_object_limit"}

    def _view(self, p, expected):
        base_keys = {"operation_id", "state", "preview", "payload_hash", "revision"}
        if type(p) is not dict or not base_keys <= set(p):
            raise ClientError("unavailable")
        v = super()._view({k: p[k] for k in base_keys}, expected)
        state = v["state"]
        if state == "applied":
            if set(p) != base_keys | {"result"}:
                raise ClientError("unavailable")
            r = p["result"]
            if (type(r) is not dict or set(r) != {"operation_id", "object_id", "name", "measured_mm", "revision"}
                    or r["operation_id"] != expected or not uid(r["object_id"])
                    or r["name"] != v["preview"]["name"] or not rev(r["revision"])
                    or r["revision"] != v["revision"] + 1):
                raise ClientError("unavailable")
            values = r["measured_mm"]
            wanted = [v["preview"]["diameter_mm"]] * 2 + [v["preview"]["height_mm"]]
            if (type(values) is not list or len(values) != 3 or
                    any(type(a) not in (int, float) or not 0 < a <= 1001 or
                        not math.isfinite(a) or abs(a-b) > 0.01 for a,b in zip(values,wanted))):
                raise ClientError("unavailable")
            v["result"] = dict(r, measured_mm=list(values))
        elif state == "outcome_unknown" and "failure" in p:
            f = p["failure"]
            if (set(p) != base_keys | {"failure"} or type(f) is not dict
                    or set(f) != {"operation_id", "error", "rollback_verified"}
                    or f["operation_id"] != expected or type(f["error"]) is not str
                    or f["error"] not in FAILURES or f["rollback_verified"] is not True):
                raise ClientError("unavailable")
            v["failure"] = dict(f)
        elif set(p) != base_keys:
            raise ClientError("unavailable")
        return v

    def apply(self, operation_id):
        if not uid(operation_id):
            raise ClientError("invalid_input")
        try:
            v = self._view(self._request("apply", {"operation_id": operation_id}), operation_id)
            if v["state"] not in ("applied", "outcome_unknown", "claimed"):
                raise ClientError("unavailable")
            return v
        except ClientError as exc:
            # A missing/malformed reply cannot prove whether the mutation happened.
            # Never retry; caller may query operation_status to reconcile.
            if str(exc) in ("unavailable", "incompatible_bridge"):
                raise ClientError("outcome_unknown") from None
            raise


class K02Adapter(Adapter):
    def __init__(self, client=None):
        super().__init__()
        if client is not None and not isinstance(client, K02Client):
            raise TypeError("explicit K02 client required")
        self.client = client

    def response(self, req):
        if (type(req) is dict and req.get("method") == "tools/call"
                and type(req.get("params")) is dict
                and req["params"].get("name") == APPLY["name"]):
            if "id" not in req:
                return None
            rid = req["id"]
            def error(code, message):
                return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}
            if type(rid) not in (str, int):
                rid = None
                return error(-32600, "Invalid request id")
            if req.get("jsonrpc") != "2.0":
                return error(-32600, "Invalid request")
            if not self.protocol.ready:
                return error(-32002, "Server not initialized")
            args = req["params"].get("arguments", {})
            if self.client is None:
                return error(-32602, "Unknown tool or invalid arguments")
            if type(args) is not dict or set(args) != {"operation_id"}:
                return error(-32602, "Unknown tool or invalid arguments")
            try:
                out = result(self.client.apply(args["operation_id"]))
            except ClientError as exc:
                out = result({"error": str(exc)}, True)
            return {"jsonrpc": "2.0", "id": rid, "result": out}
        out = super().response(req)
        if out and type(req) is dict and "result" in out:
            if req.get("method") == "initialize":
                out["result"]["serverInfo"] = {"name": "blender-connector-k02-offline", "version": "0.0.13-k02-dev"}
            elif req.get("method") == "tools/list" and self.client is not None:
                items = copy.deepcopy(out["result"]["tools"] + [APPLY])
                descriptions = {
                    "blender_write_status": "Read the isolated synthetic K02 context and revision.",
                    "blender_plan_create_cylinder": "Create a pending cylinder plan; no geometry until separate locally approved apply.",
                    "blender_operation_status": "Read operation state and measured result if applied; reconcile uncertain replies.",
                }
                for item in items:
                    if item["name"] in descriptions:
                        item["description"] = descriptions[item["name"]]
                out["result"]["tools"] = items
        return out
