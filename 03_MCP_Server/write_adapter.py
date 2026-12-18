"""K01 plan-only stdio MCP candidate; separate from the accepted read-only adapter."""
import json
import os
import sys
from write_client import WriteClient, ClientError, UUID, unique
from write_probe import Probe, result

VERSION="0.0.12-k01"
ID={"type":"string","pattern":"^"+UUID+"$"}
DIM={"type":"number","minimum":1,"maximum":1000}


def tool(name,desc,props,read):
    return {"name":name,"description":desc,"inputSchema":{"type":"object","properties":props,
            "required":list(props),"additionalProperties":False},
            "annotations":{"readOnlyHint":read,"destructiveHint":False,"idempotentHint":read,"openWorldHint":False}}


STATUS=tool("blender_write_status","Read the local synthetic K01 context; geometry disabled.",{},True)
PLAN=tool("blender_plan_create_cylinder","Create a pending cylinder plan only; local approval required; no geometry.",
          {"request_id":ID,"session_id":ID,"scene_id":ID,"revision":{"type":"integer","minimum":0,"maximum":2**53-1},
           "name":{"type":"string","pattern":"^[A-Za-z0-9_-]{1,40}$"},"diameter_mm":DIM,"height_mm":DIM},False)
OP=tool("blender_operation_status","Read a K01 plan state.",{"operation_id":ID},True)


class Adapter:
    def __init__(self,pairing=None,enabled=False,reinit=False):
        self.protocol=Probe(False,reinit)
        self.client=None
        if enabled:
            try:
                self.client=WriteClient(pairing)
            except ClientError:
                pass

    def response(self,req):
        # Reuse validated handshake only, never delegate a tool call to K00.
        if type(req) is not dict or req.get("method") not in ("tools/list","tools/call"):
            out=self.protocol.response(req)
            if out and type(req) is dict and req.get("method")=="initialize" and "result" in out:
                out["result"]["serverInfo"]={"name":"blender-connector-k01","version":VERSION}
            return out
        rid=req.get("id")
        def err(code,msg):
            return {"jsonrpc":"2.0","id":rid,"error":{"code":code,"message":msg}}
        if "id" not in req:
            return None
        if type(rid) not in (str,int):
            rid=None
            return err(-32600,"Invalid request id")
        if req.get("jsonrpc")!="2.0":
            return err(-32600,"Invalid request")
        if not self.protocol.ready:
            return err(-32002,"Server not initialized")
        p=req.get("params",{})
        if type(p) is not dict:
            return err(-32602,"Invalid params")
        if req["method"]=="tools/list":
            out={"tools":[STATUS,PLAN,OP] if self.client else [STATUS]}
        else:
            name,args=p.get("name"),p.get("arguments",{})
            if name not in (STATUS["name"],PLAN["name"],OP["name"]) or type(args) is not dict:
                return err(-32602,"Unknown tool or invalid arguments")
            if not self.client:
                out=result({"error":"write_disabled"},True)
            else:
                try:
                    if name==STATUS["name"] and not args:
                        v=self.client.status()
                    elif name==PLAN["name"]:
                        v=self.client.plan(args)
                    elif name==OP["name"] and set(args)=={"operation_id"}:
                        v=self.client.operation(args["operation_id"])
                    else:
                        raise ClientError("invalid_input")
                    out=result(v)
                except ClientError as exc:
                    out=result({"error":str(exc)},True)
        return {"jsonrpc":"2.0","id":rid,"result":out}


def main():
    for key in ("CONTROL_PLANE_API_KEY","OPENAI_API_KEY","BLENDER_CONNECTOR_PAIRING","BLENDER_CONNECTOR_K00_WRITE"):
        os.environ.pop(key,None)
    a=Adapter(os.environ.pop("BLENDER_CONNECTOR_K01_PAIRING",None),
              os.environ.pop("BLENDER_CONNECTOR_K01_PLAN","")=="1",
              os.environ.pop("BLENDER_CONNECTOR_TUNNEL_REINIT","")=="1")
    while True:
        line=sys.stdin.buffer.readline(65537)
        if not line or len(line)>65536:
            break
        try:
            req=json.loads(line,object_pairs_hook=unique)
        except (ValueError,RecursionError):
            out={"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Parse error"}}
        else:
            out=a.response(req)
        if out is not None:
            print(json.dumps(out,separators=(",",":"),allow_nan=False),flush=True)


if __name__=="__main__":
    main()
