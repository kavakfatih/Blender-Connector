"""K01b strict complete-frame HTTP parser and allowlisted dispatch.

Offline candidate: no socket listener or add-on registration. The eventual
bounded socket receiver must enforce framing/deadline before calling this.
"""
import hmac
import json
import math
import re
from .write_gate import GateError

MAX_HEADER = 8192
MAX_BODY = 8192
ROUTES = {"/v2/write/status", "/v2/write/plan", "/v2/write/operation",
          "/v2/write/apply"}
HEADER_NAME = re.compile(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+")


class HttpError(Exception):
    def __init__(self, status, code):
        self.status, self.code = status, code


def reject(status, code):
    raise HttpError(status, code)


def pairs(items):
    out = {}
    for key, value in items:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


def invalid_constant(_):
    raise ValueError("nonfinite")


def finite_float(value):
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("nonfinite")
    return result


def parse(raw, expected_host, token, prefix="/v2/write/"):
    if type(raw) is not bytes or len(raw) > MAX_HEADER + 4 + MAX_BODY:
        reject(413, "request_too_large")
    head, sep, body = raw.partition(b"\r\n\r\n")
    if not sep or len(head) > MAX_HEADER:
        reject(400, "invalid_request")
    try:
        lines = head.decode("ascii").split("\r\n")
        method, path, version = lines[0].split(" ")
        if version != "HTTP/1.1":
            raise ValueError
        headers = {}
        for line in lines[1:]:
            key, value = line.split(":", 1)
            if not HEADER_NAME.fullmatch(key) or key.lower() in headers:
                raise ValueError
            if any(ord(c) < 32 or ord(c) == 127 for c in value):
                raise ValueError
            headers[key.lower()] = value.strip(" ")
    except (UnicodeError, ValueError):
        reject(400, "invalid_request")
    if headers.get("host") != expected_host:
        reject(400, "invalid_host")
    if not token or not hmac.compare_digest(headers.get("authorization", ""), "Bearer " + token):
        reject(401, "unauthorized")
    if method != "POST":
        reject(405, "method_not_allowed")
    if prefix not in ("/v2/write/", "/v4/write/") or not path.startswith(prefix):
        reject(404, "unknown_endpoint")
    path = "/v2/write/" + path[len(prefix):]
    if path not in ROUTES:
        reject(404, "unknown_endpoint")
    if "transfer-encoding" in headers or "expect" in headers:
        reject(400, "invalid_framing")
    length = headers.get("content-length", "")
    if not re.fullmatch(r"0|[1-9][0-9]{0,4}", length):
        reject(400, "invalid_framing")
    if int(length) > MAX_BODY:
        reject(413, "request_too_large")
    if len(body) != int(length):
        reject(400, "invalid_framing")
    if headers.get("content-type") != "application/json":
        reject(400, "invalid_content_type")
    try:
        data = json.loads(body.decode("utf-8"), object_pairs_hook=pairs,
                          parse_constant=invalid_constant, parse_float=finite_float)
        if type(data) is not dict:
            raise ValueError
    except (UnicodeError, ValueError, RecursionError):
        reject(400, "invalid_json")
    return path, data


def dispatch(raw, expected_host, token, host, prefix="/v2/write/"):
    """Only four typed routes; no local approval/revoke/arm methods."""
    try:
        path, data = parse(raw, expected_host, token, prefix)
        if path == "/v2/write/status" and not data:
            result = host.status()
        elif path == "/v2/write/plan":
            result = host.plan(data)
        elif path in ("/v2/write/operation", "/v2/write/apply") and set(data) == {"operation_id"}:
            result = (host.operation_status(data["operation_id"]) if path.endswith("/operation")
                      else host.apply(data["operation_id"]))
        else:
            reject(400, "invalid_input")
        return 200, result
    except HttpError as exc:
        return exc.status, {"error": exc.code}
    except GateError as exc:
        return 409, {"error": str(exc)}
    except Exception:
        # Fail closed; do not expose paths, input or traceback.
        return 503, {"error": "unavailable"}
