"""Separate, explicitly opted-in K04 candidate stdio adapter. No live registration."""
import json
import os
import sys
from k02_candidate import K02Client, K02Adapter
from write_client import ClientError, unique

VERSION = "0.0.14-k04-candidate"
BLOCKED = ("BLENDER_CONNECTOR_PAIRING", "BLENDER_CONNECTOR_K00_WRITE",
           "BLENDER_CONNECTOR_K01_PAIRING", "BLENDER_CONNECTOR_K01_PLAN", "BC_K03_TEST_PAIRING")


class K04Client(K02Client):
    _protocol = "bc-write-v4"
    _path = "/v4/write/"


def bad_constant(_):
    raise ValueError("invalid JSON")


def main():
    blocked = any(k in os.environ for k in BLOCKED)
    for key in (*BLOCKED,"CONTROL_PLANE_API_KEY","OPENAI_API_KEY"):
        os.environ.pop(key,None)
    enabled = os.environ.pop("BLENDER_CONNECTOR_K04_APPLY","") == "1"
    pairing = os.environ.pop("BLENDER_CONNECTOR_K04_PAIRING",None)
    reinit = os.environ.pop("BLENDER_CONNECTOR_TUNNEL_REINIT","") == "1"
    client = None
    if enabled and not blocked and sys.argv[1:] == []:
        try:
            client = K04Client(pairing)
        except ClientError:
            pass
    del pairing
    adapter = K02Adapter(client)
    adapter.protocol.allow_reinitialize = bool(reinit and client)
    while True:
        raw = sys.stdin.buffer.readline(65537)
        if not raw or len(raw)>65536:
            break
        try:
            req = json.loads(raw,object_pairs_hook=unique,parse_constant=bad_constant)
        except (ValueError,RecursionError):
            out={"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Parse error"}}
        else:
            try:
                out=adapter.response(req)
                if out and type(req) is dict and req.get("method")=="initialize" and "result" in out:
                    out["result"]["serverInfo"]={"name":"blender-connector-k04-candidate","version":VERSION}
                if out is not None:
                    json.dumps(out,allow_nan=False)
            except Exception:
                out={"jsonrpc":"2.0","id":None,"error":{"code":-32603,"message":"Internal error"}}
        if out is not None:
            print(json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)


if __name__=="__main__":
    main()
