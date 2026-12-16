"""Read-only Blender client; never follows redirects or contacts non-loopback hosts."""
import http.client
import json
import math
import re

MAX_RESPONSE = 2_100_000
BRIDGE_VERSION = "0.0.5"

class PairingError(ValueError):
    pass

class BridgeError(RuntimeError):
    pass

def parse_pairing(raw):
    if not isinstance(raw, str) or len(raw) > 1024:
        raise PairingError("Invalid pairing data")
    try:
        data = json.loads(raw)
        if not isinstance(data, dict) or set(data) != {"endpoint", "token"}:
            raise ValueError
        endpoint, token = data["endpoint"], data["token"]
        if not isinstance(endpoint, str) or not isinstance(token, str):
            raise ValueError
        match = re.fullmatch(r"http://127[.]0[.]0[.]1:([1-9][0-9]{0,4})", endpoint)
        if not match or not 1 <= int(match.group(1)) <= 65535:
            raise ValueError
        if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
            raise ValueError
        return int(match.group(1)), token
    except (ValueError, TypeError):
        raise PairingError("Invalid local pairing data") from None

class BlenderClient:
    def __init__(self, raw):
        self._port, self._token = parse_pairing(raw)

    def _get(self, path):
        if path not in ("/v1/health", "/v1/scene"):
            raise BridgeError("Unsupported request")
        conn = http.client.HTTPConnection("127.0.0.1", self._port, timeout=2)
        try:
            conn.request("GET", path, headers={"Authorization": "Bearer " + self._token})
            res = conn.getresponse()
            if res.status != 200:
                raise BridgeError("Bridge rejected request (HTTP %d)" % res.status)
            if res.getheader("Content-Type") != "application/json":
                raise BridgeError("Unexpected response type")
            length = res.getheader("Content-Length")
            if length is None or not length.isdecimal() or int(length) > MAX_RESPONSE:
                raise BridgeError("Invalid response length")
            body = res.read(int(length))
            if len(body) != int(length):
                raise BridgeError("Incomplete bridge response")
            data = json.loads(body)
            if not isinstance(data, dict):
                raise BridgeError("Invalid bridge response")
            return data
        except (OSError, http.client.HTTPException, ValueError, RecursionError):
            raise BridgeError("Invalid or unreachable local bridge") from None
        finally:
            conn.close()

    def health(self):
        data = self._get("/v1/health")
        if (data.get("status") != "ok" or data.get("bridge_version") != BRIDGE_VERSION
                or type(data.get("snapshot_ready")) is not bool):
            raise BridgeError("Incompatible bridge")
        return data

    def scene(self):
        data = self._get("/v1/scene")
        scene, age = data.get("scene"), data.get("snapshot_age_seconds")
        if type(age) not in (int, float) or not math.isfinite(age) or not 0 <= age <= 5.001:
            raise BridgeError("Invalid or stale snapshot")
        if not isinstance(scene, dict):
            raise BridgeError("Invalid scene")
        count, objects = scene.get("object_count"), scene.get("objects")
        units = scene.get("units")
        if (not isinstance(scene.get("scene"), str) or type(count) is not int or count < 0
                or not isinstance(objects, list) or len(objects) != min(200, count)
                or type(scene.get("objects_truncated")) is not bool
                or scene["objects_truncated"] != (count > 200)
                or not isinstance(units, dict) or not isinstance(units.get("system"), str)
                or type(units.get("scale_length")) not in (int, float)
                or not math.isfinite(units["scale_length"]) or units["scale_length"] <= 0):
            raise BridgeError("Invalid scene summary")
        for obj in objects:
            if not isinstance(obj, dict):
                raise BridgeError("Invalid scene object")
            dims = obj.get("dimensions_bu")
            if (not isinstance(obj.get("name"), str) or not isinstance(obj.get("type"), str)
                    or not isinstance(dims, list) or len(dims) != 3
                    or any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in dims)):
                raise BridgeError("Invalid object dimensions")
        return scene

class BlenderSession:
    def __init__(self):
        self._client = None

    @property
    def paired(self):
        return self._client is not None

    def pair(self, raw):
        candidate = BlenderClient(raw)
        status = candidate.health()
        self._client = candidate
        return status

    def disconnect(self):
        self._client = None

    def status(self):
        if not self.paired:
            return "Not paired"
        try:
            return "Connected" if self._client.health()["snapshot_ready"] else "Waiting for snapshot"
        except BridgeError:
            return "Unavailable"

    def read_scene(self):
        if not self.paired:
            raise BridgeError("Blender not paired")
        return self._client.scene()
