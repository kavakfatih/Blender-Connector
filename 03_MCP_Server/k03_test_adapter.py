"""Windows K03 headless test stdio entrypoint. Not a tunnel adapter or plugin."""
import json
import os
import sys
from k02_candidate import K02Adapter, K02Client
from write_client import ClientError, unique

VERSION = "0.0.13-k03-test"
BLOCKED = ("CONTROL_PLANE_API_KEY", "OPENAI_API_KEY", "BLENDER_CONNECTOR_PAIRING",
           "BLENDER_CONNECTOR_TUNNEL_REINIT", "BLENDER_CONNECTOR_K00_WRITE",
           "BLENDER_CONNECTOR_K01_PLAN", "BLENDER_CONNECTOR_K01_PAIRING")


def bad_constant(_):
    raise ValueError("invalid JSON")


def main():
    blocked = any(key in os.environ for key in BLOCKED)
    for key in BLOCKED:
        os.environ.pop(key, None)
    pairing = os.environ.pop("BC_K03_TEST_PAIRING", None)
    client = None
    # No reinitialization, no live launcher, no tool enablement with tunnel credentials.
    if not blocked and sys.argv[1:] == ["--offline-test"] and pairing is not None:
        try:
            client = K02Client(pairing)
        except ClientError:
            pass
    del pairing
    adapter = K02Adapter(client)
    while True:
        raw = sys.stdin.buffer.readline(65537)
        if not raw or len(raw) > 65536:
            break
        try:
            req = json.loads(raw, object_pairs_hook=unique, parse_constant=bad_constant)
        except (ValueError, RecursionError):
            out = {"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Parse error"}}
        else:
            try:
                out = adapter.response(req)
                if out and type(req) is dict and req.get("method") == "initialize" and "result" in out:
                    out["result"]["serverInfo"] = {"name":"blender-connector-k03-headless-test","version":VERSION}
                if out is not None:
                    # Strict serialization catches e.g. invalid numerical response.
                    json.dumps(out, allow_nan=False)
            except Exception:
                # Never expose request contents or local paths.
                out = {"jsonrpc":"2.0","id":None,"error":{"code":-32603,"message":"Internal error"}}
        if out is not None:
            print(json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)


if __name__ == "__main__":
    main()
