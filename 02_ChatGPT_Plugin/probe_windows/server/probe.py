"""Minimal standalone MCP stdio feasibility probe, not a production server."""
import json
import platform
import re
import sys

VERSIONS = {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"}
TOOL = {
    "name": "connector_ping",
    "description": "Echo a synthetic challenge and report the runtime OS. No Blender, file or network access.",
    "inputSchema": {"type": "object", "properties": {"challenge": {"type": "string", "pattern": "^[A-Za-z0-9_-]{1,64}$"}}, "required": ["challenge"], "additionalProperties": False},
    "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
}

def response(req):
    rid = req.get("id") if isinstance(req, dict) else None
    def error(code, message):
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": message}}
    if not isinstance(req, dict) or req.get("jsonrpc") != "2.0" or not isinstance(req.get("method"), str):
        return error(-32600, "Invalid request")
    if "id" not in req:
        return None
    method = req["method"]
    params = req.get("params", {})
    if not isinstance(params, dict):
        return error(-32602, "Invalid params")
    if method == "initialize":
        version = params.get("protocolVersion")
        version = version if isinstance(version, str) and version in VERSIONS else "2025-11-25"
        result = {"protocolVersion": version, "capabilities": {"tools": {}}, "serverInfo": {"name": "blender-connector-probe-windows", "version": "0.0.3"}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [TOOL]}
    elif method == "tools/call":
        if params.get("name") != TOOL["name"]:
            return error(-32602, "Unknown tool")
        args = params.get("arguments")
        if not isinstance(args, dict) or set(args) != {"challenge"} or not isinstance(args["challenge"], str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", args["challenge"]):
            return error(-32602, "Invalid synthetic challenge")
        data = {"status": "ok", "challenge": args["challenge"], "runtime_os": platform.system(), "probe_version": "0.0.3", "blender_connected": False}
        result = {"content": [{"type": "text", "text": json.dumps(data)}], "isError": False}
    else:
        return error(-32601, "Method not found")
    return {"jsonrpc": "2.0", "id": rid, "result": result}

def main():
    while True:
        line = sys.stdin.buffer.readline(65537)
        if not line:
            break
        if len(line) > 65536:
            break  # bound memory; terminate on oversized input
        try:
            req = json.loads(line)
        except (ValueError, UnicodeError):
            out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        else:
            out = response(req)
        if out is not None:
            print(json.dumps(out, separators=(",", ":")), flush=True)

if __name__ == "__main__":
    main()
