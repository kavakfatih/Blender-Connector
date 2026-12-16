"""UI-independent controller for the local diagnostic service."""
import json
from urllib.request import Request, build_opener, ProxyHandler
from core import ConnectorService

class DesktopController:
    def __init__(self, factory=ConnectorService):
        self._factory = factory
        self._service = None

    @property
    def running(self):
        return self._service is not None

    def start(self):
        if self.running:
            raise RuntimeError("Service already running")
        self._service = self._factory().start()

    def stop(self):
        if self._service is not None:
            self._service.stop()
            self._service = None

    def status(self):
        if not self.running:
            return {"service": "stopped", "endpoint": None,
                    "blender_connected": False, "chatgpt_connected": False}
        service = self._service
        try:
            request = Request(service.endpoint + "/v1/health",
                              headers={"Authorization": "Bearer " + service.token})
            with build_opener(ProxyHandler({})).open(request, timeout=3) as response:
                data = json.load(response)
            if data.get("status") != "ok":
                raise ValueError("Invalid health response")
            # Current service has no integration capability. Do not infer a connection.
            return {"service": "running", "endpoint": service.endpoint,
                    "blender_connected": False, "chatgpt_connected": False,
                    "core_version": data["version"]}
        except (OSError, ValueError, KeyError, RuntimeError):
            return {"service": "unreachable", "endpoint": None,
                    "blender_connected": False, "chatgpt_connected": False}
