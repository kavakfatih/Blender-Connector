# BC-TEST-013 — K01 plan-only live tunnel candidate

Experimental acceptance bundle, NOT a release or geometry capability. Use only after successful pinned Windows CI and ZIP hash check. Extract to C:\BlenderConnector\K01Tunnel. Existing TunnelClient and restricted runtime key required. Never send any key/pairing to chat or GitHub. Turn off Windows clipboard history/sync before copying; clear current clipboard and history after test.

Open separate factory GUI (no production file):
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --factory-startup --disable-autoexec --python-exit-code 1 --python "C:\BlenderConnector\K01Tunnel\05_Tests\k01_tunnel_gui.py"
```
In fresh PowerShell run Start-K01Tunnel.ps1 after inspecting the script. Enter existing tunnel ID, explicit K01-PLAN consent and restricted runtime key locally. When prompted, start empty K01 pilot in Blender, copy temporary local pairing and paste it into the hidden prompt. Pairing expires with 60 seconds inactivity; no automatic retry or new arm. Refresh the existing authorized test connector tool catalog, verify exactly status/plan/operation and write annotation. In normal chat read status, plan Ø100 x 20 mm with unique UUID, read pending state, manually approve, read approved state; no apply or approval tool, no objects created. Repeat read/replay as needed, stop/revoke in Blender, verify access refused, Ctrl+C tunnel, confirm environment cleanup and /readyz unreachable, clear clipboard history, close Blender unsaved. No external keys in CI. If failed, stop rather than bypass authorization. K01 remains open until real evidence.
