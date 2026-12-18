"""Isolated K01 typed HTTP v2 client: loopback only; no retries or fallback."""
import json
import math
import re
import socket
import time

UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}"
ERRORS = {"write_disabled","wrong_scene","stale_revision","approval_required",
          "approval_expired","conflict","invalid_input","limit_reached","unavailable",
          "outcome_unknown","unknown_operation","busy","unauthorized","apply_not_available"}
MAX_FRAME = 16388


class ClientError(Exception):
    pass


def unique(items):
    out = {}
    for k,v in items:
        if k in out:
            raise ValueError("duplicate")
        out[k] = v
    return out


def uid(v):
    return type(v) is str and re.fullmatch(UUID,v) is not None


def rev(v):
    return type(v) is int and 0 <= v <= 2**53-1


def dimension(v):
    return type(v) in (int,float) and 1 <= v <= 1000 and math.isfinite(v)


def preview(p):
    return (type(p) is dict and set(p)=={"name","diameter_mm","height_mm"}
            and type(p["name"]) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,40}",p["name"])
            and dimension(p["diameter_mm"]) and dimension(p["height_mm"]))


def plan_ok(p):
    return (type(p) is dict and set(p)=={"session_id","scene_id","request_id","revision",
                                         "name","diameter_mm","height_mm"}
            and all(uid(p[k]) for k in ("session_id","scene_id","request_id"))
            and rev(p["revision"]) and preview({k:p[k] for k in ("name","diameter_mm","height_mm")}))


class WriteClient:
    # K01 retains its exact three-route contract. Offline K02 tests subclass it.
    _routes = frozenset(("status", "plan", "operation"))
    _errors = frozenset(ERRORS)
    _protocol = "bc-write-v2"
    _path = "/v2/write/"
    def __init__(self, pairing):
        try:
            if type(pairing) is not str or len(pairing)>1024:
                raise ValueError
            p=json.loads(pairing,object_pairs_hook=unique)
            if type(p) is not dict or set(p)!={"protocol","endpoint","token"} or p["protocol"]!=self._protocol:
                raise ValueError
            m=re.fullmatch(r"127[.]0[.]0[.]1:([1-9][0-9]{0,4})",p["endpoint"])
            if not m or int(m.group(1))>65535 or not re.fullmatch(r"[A-Za-z0-9_-]{43}",p["token"]):
                raise ValueError
            self.port,self.token=int(m.group(1)),p["token"]
        except (ValueError,TypeError,RecursionError):
            raise ClientError("invalid_pairing") from None

    def _request(self,route,args):
        if route not in self._routes:
            raise ClientError("invalid_input")
        body=json.dumps(args,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
        if len(body)>8192:
            raise ClientError("invalid_input")
        frame=(f"POST {self._path}{route} HTTP/1.1\r\nHost: 127.0.0.1:{self.port}\r\n"
               f"Authorization: Bearer {self.token}\r\nContent-Type: application/json\r\n"
               f"Content-Length: {len(body)}\r\nConnection: close\r\n\r\n").encode("ascii")+body
        deadline=time.monotonic()+3
        try:
            with socket.create_connection(("127.0.0.1",self.port),timeout=3) as sock:
                sock.settimeout(max(0.001,deadline-time.monotonic()))
                sock.sendall(frame)
                sock.shutdown(socket.SHUT_WR)
                raw=bytearray()
                while True:
                    left=deadline-time.monotonic()
                    if left<=0:
                        raise TimeoutError
                    sock.settimeout(left)
                    part=sock.recv(min(4096,MAX_FRAME+1-len(raw)))
                    if not part:
                        break
                    raw.extend(part)
                    if len(raw)>MAX_FRAME:
                        raise ValueError
            head,sep,data=bytes(raw).partition(b"\r\n\r\n")
            if not sep or len(head)>8192:
                raise ValueError
            lines=head.decode("ascii").split("\r\n")
            version,code,_=lines[0].split(" ",2)
            if version!="HTTP/1.1" or not re.fullmatch("[0-9]{3}",code):
                raise ValueError
            headers={}
            for line in lines[1:]:
                k,v=line.split(":",1)
                k=k.lower()
                if k in headers:
                    raise ValueError
                headers[k]=v.strip()
            if headers.get("x-bc-protocol")!=self._protocol:
                raise ClientError("incompatible_bridge")
            if ("transfer-encoding" in headers or headers.get("content-type")!="application/json"
                or not re.fullmatch(r"0|[1-9][0-9]{0,4}",headers.get("content-length",""))
                or len(data)!=int(headers["content-length"]) or len(data)>8192):
                raise ValueError
            p=json.loads(data.decode("utf-8"),object_pairs_hook=unique)
            if type(p) is not dict:
                raise ValueError
            if code!="200":
                e=p.get("error")
                raise ClientError(e if type(e) is str and e in self._errors else "unavailable")
            return p
        except (OSError,ValueError,RecursionError):
            raise ClientError("unavailable") from None

    def status(self):
        p=self._request("status",{})
        if set(p)!={"session_id","scene_id","revision"} or not uid(p["session_id"]) or not uid(p["scene_id"]) or not rev(p["revision"]):
            raise ClientError("unavailable")
        return p

    def _view(self,p,expected):
        if (set(p)!={"operation_id","state","preview","payload_hash","revision"} or p["operation_id"]!=expected
            or type(p["state"]) is not str or p["state"] not in {"pending","approved","expired","rejected",
                "stale_revision","claimed","applied","outcome_unknown"} or not preview(p["preview"])
            or type(p["payload_hash"]) is not str or not re.fullmatch("[0-9a-f]{64}",p["payload_hash"])
            or not rev(p["revision"])):
            raise ClientError("unavailable")
        return {k:p[k] for k in ("operation_id","state","preview","revision")}

    def plan(self,args):
        if not plan_ok(args):
            raise ClientError("invalid_input")
        p=self._view(self._request("plan",args),args["request_id"])
        if p["revision"]!=args["revision"] or any(p["preview"][k]!=args[k] for k in p["preview"]):
            raise ClientError("unavailable")
        return p

    def operation(self,operation_id):
        if not uid(operation_id):
            raise ClientError("invalid_input")
        return self._view(self._request("operation",{"operation_id":operation_id}),operation_id)
