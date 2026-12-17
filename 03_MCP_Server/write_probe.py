"""K00 isolated stdio MCP probe. No Blender, network or application file access."""
import json
import os
import platform
import re
import sys
import uuid

VERSION = "0.0.11-k00"
VERSIONS = {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"}
LIMIT = 128
UUID_PATTERN = r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"


def tool(name, description, properties, required, read_only):
    return {"name": name, "description": description,
            "inputSchema": {"type": "object", "properties": properties,
                            "required": required, "additionalProperties": False},
            "annotations": {"readOnlyHint": read_only, "destructiveHint": False,
                            "idempotentHint": True, "openWorldHint": False}}


READ = tool("connector_counter_read", "Read the synthetic process-local counter; no Blender access.",
            {}, [], True)
WRITE = tool("connector_counter_increment",
             "Increment only a temporary synthetic counter by one. Requires local K00 opt-in. "
             "Retry the same UUID only within the same process session; no Blender or file access.",
             {"request_id": {"type": "string", "pattern": "^" + UUID_PATTERN + "$"},
              "session_id": {"type": "string", "pattern": "^" + UUID_PATTERN + "$"}},
             ["request_id", "session_id"], False)


def result(data, failed=False):
    return {"content": [{"type": "text", "text": json.dumps(data, allow_nan=False)}],
            "isError": failed}


class Probe:
    def __init__(self, enabled=False, allow_reinitialize=False):
        self.enabled = enabled
        self.allow_reinitialize = allow_reinitialize
        self.initialized = self.ready = False
        self.session_id = str(uuid.uuid4())
        self.operations = {}

    def state(self):
        return {"status": "ok", "session_id": self.session_id,
                "counter": len(self.operations), "write_enabled": self.enabled,
                "runtime_os": platform.system(), "probe_version": VERSION}

    def response(self, req):
        rid = req.get("id") if isinstance(req, dict) else None

        def error(code, message):
            return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}

        if isinstance(req, dict) and "id" in req and type(rid) not in (str, int):
            rid = None
            return error(-32600, "Invalid request id")
        if not isinstance(req, dict) or req.get("jsonrpc") != "2.0" or not isinstance(req.get("method"), str):
            return error(-32600, "Invalid request")
        method = req["method"]
        params = req.get("params", {})
        if "id" not in req:
            if method == "notifications/initialized" and self.initialized and isinstance(params, dict):
                self.ready = True
            return None
        if not isinstance(params, dict):
            return error(-32602, "Invalid params")
        if method == "initialize":
            if self.initialized and not self.allow_reinitialize:
                return error(-32600, "Already initialized")
            requested = params.get("protocolVersion")
            if not isinstance(requested, str) or not requested:
                return error(-32602, "Invalid protocol version")
            self.initialized, self.ready = True, False
            out = {"protocolVersion": requested if requested in VERSIONS else "2025-11-25",
                   "capabilities": {"tools": {}},
                   "serverInfo": {"name": "blender-connector-k00-probe", "version": VERSION}}
        elif method == "ping":
            out = {}
        elif not self.ready:
            return error(-32002, "Server not initialized")
        elif method == "tools/list":
            out = {"tools": [READ, WRITE] if self.enabled else [READ]}
        elif method == "tools/call":
            name, args = params.get("name"), params.get("arguments", {})
            if not isinstance(args, dict):
                return error(-32602, "Invalid arguments")
            if name == READ["name"]:
                if args:
                    return error(-32602, "No arguments accepted")
                out = result(self.state())
            elif name == WRITE["name"]:
                if not self.enabled:
                    out = result({"status": "write_disabled"}, True)
                elif (set(args) != {"request_id", "session_id"} or
                      any(not isinstance(v, str) or not re.fullmatch(UUID_PATTERN, v)
                          for v in args.values())):
                    return error(-32602, "Invalid UUID arguments")
                elif args["session_id"] != self.session_id:
                    out = result({"status": "wrong_session"}, True)
                else:
                    operation = args["request_id"]
                    replay = operation in self.operations
                    if not replay and len(self.operations) >= LIMIT:
                        out = result({"status": "limit_reached"}, True)
                    else:
                        if not replay:
                            self.operations[operation] = len(self.operations) + 1
                        after = self.operations[operation]
                        out = result({**self.state(), "request_id": operation,
                                      "before": after - 1, "after": after, "replayed": replay})
            else:
                return error(-32602, "Unknown tool")
        else:
            return error(-32601, "Method not found")
        return {"jsonrpc": "2.0", "id": rid, "result": out}


def unique_keys(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("Duplicate key")
        value[key] = item
    return value


def main():
    for key in ("CONTROL_PLANE_API_KEY", "OPENAI_API_KEY", "BLENDER_CONNECTOR_PAIRING"):
        os.environ.pop(key, None)
    enabled = os.environ.pop("BLENDER_CONNECTOR_K00_WRITE", "") == "1"
    reinit = os.environ.pop("BLENDER_CONNECTOR_TUNNEL_REINIT", "") == "1"
    probe = Probe(enabled, reinit)
    while True:
        line = sys.stdin.buffer.readline(65537)
        if not line or len(line) > 65536:
            break
        try:
            req = json.loads(line, object_pairs_hook=unique_keys)
        except (ValueError, UnicodeError, RecursionError):
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        else:
            out = probe.response(req)
        if out is not None:
            print(json.dumps(out, separators=(",", ":"), allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
