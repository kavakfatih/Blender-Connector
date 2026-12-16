"""CI only. Exercise a freshly built local package, without a model turn or login."""
import itertools
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import threading
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "local probe"
MARKET = PACKAGE / ".agents/plugins/marketplace.json"
PLUGIN = "blender-connector-probe-windows"
SERVER = "blender-probe-windows"


def check(proc):
    ids = itertools.count(1)

    def send(message):
        print(json.dumps(message), file=proc.stdin, flush=True)

    def request(method, **params):
        rid = next(ids)
        print("::notice::Checking", method, flush=True)
        send({"id": rid, "method": method, "params": params})
        for line in proc.stdout:
            response = json.loads(line)
            if response.get("id") == rid and "method" not in response:
                if "error" in response:
                    error = response["error"]
                    print(f'::error::{method} returned RPC error {int(error["code"])}', flush=True)
                    raise RuntimeError(method)
                return response["result"]
        raise RuntimeError("Host exited during " + method)

    request("initialize", clientInfo={"name": "bcdiag", "version": "1"},
            capabilities={"experimentalApi": True})
    send({"method": "initialized"})
    result = request("plugin/list", cwds=[str(PACKAGE)], marketplaceKinds=["local"])
    market, = [m for m in result["marketplaces"] if m["name"] == "blender-connector-windows"]
    plugin, = market["plugins"]
    assert plugin["name"] == PLUGIN and not plugin["installed"]
    request("plugin/install", marketplacePath=str(MARKET), pluginName=PLUGIN)
    thread = request("thread/start", ephemeral=True, sandbox="read-only")["thread"]["id"]
    status = request("mcpServerStatus/list", threadId=thread, serverName=SERVER)
    print("::notice::Matching servers", len(status["data"]), flush=True)
    server, = status["data"]
    print("::notice::Plugin linked", bool(server["pluginId"]), "discovery error",
          bool(server["toolsError"]), "tool count", len(server["tools"]), flush=True)
    assert server["pluginId"] and not server["toolsError"]
    assert list(server["tools"]) == ["connector_ping"]
    response = request("mcpServer/tool/call", threadId=thread, server=SERVER,
                       tool="connector_ping", arguments={"challenge": "BC-CATALOG"})
    assert not response.get("isError")
    assert json.loads(response["content"][0]["text"]) == {
        "status": "ok", "challenge": "BC-CATALOG", "runtime_os": platform.system(),
        "probe_version": "0.0.3", "blender_connected": False,
    }
    print("::notice::CODEX_LOCAL_CATALOG_OK", platform.system(), flush=True)


def main():
    if not __debug__ or not MARKET.is_file():
        raise RuntimeError("Expected assertions and a freshly extracted CI catalog")
    profile = tempfile.TemporaryDirectory(prefix="bc-host-")
    home = profile.name
    try:
        env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "TEMP", "TMP", "PATHEXT")
               if k in os.environ}
        env.update(HOME=home, USERPROFILE=home, CODEX_HOME=home, APPDATA=home, LOCALAPPDATA=home)
        Path(home, "config.toml").write_text("[analytics]\nenabled=false\n", encoding="utf-8")
        with subprocess.Popen([sys.argv[1], "app-server"], cwd=home, env=env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, encoding="utf-8",
                              stderr=subprocess.DEVNULL) as proc:
            timer = threading.Timer(75, proc.kill)
            timer.start()
            try:
                check(proc)
            finally:
                proc.stdin.close()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                timer.cancel()
    finally:
        # Windows may still hold the cached PyInstaller EXE while the
        # child exits after pipe closure. Never ignore a permanent lock.
        deadline = time.monotonic() + 15
        while True:
            try:
                profile.cleanup()
                break
            except PermissionError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(0.25)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Publish only local code locations, never raw paths or host messages.
        frames = [str(f.lineno) for f in traceback.extract_tb(exc.__traceback__) if f.filename == __file__]
        print("::error::Catalog check", type(exc).__name__, "at lines", ",".join(frames))
        sys.exit(1)
