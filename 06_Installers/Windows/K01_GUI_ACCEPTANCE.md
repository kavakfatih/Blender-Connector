# K01 GUI acceptance (source-only, experimental)

Prerequisite: K01 headless CI PASS on Blender 5.3.1. Verified source revision: 7749d3d3ff70ce65189051aa54047338ce571414 (Windows run 50128912981). Launch a separate Blender process using the verified clean checkout and factory startup. No production file, no add-on installation, no tunnel, no API key or clipboard. This is a local test of actual GUI confirmation, not normal ChatGPT tool acceptance.

PowerShell (replace Blender executable path with the existing installation):
```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' --factory-startup --disable-autoexec --python-exit-code 1 --python 'C:\BlenderConnector\K01Verification\05_Tests\k01_gui_acceptance.py'
```

1. In the fresh Blender window, press N in 3D View, select Connector.
2. In K01 security pilot, click Start empty synthetic K01 pilot and confirm. The new scene must be empty.
3. In K01 local GUI acceptance, click Create / replay fixed test plan. Repeated clicks reuse the same operation ID within a pilot. Expect PENDING, name K01_GUI_Preview, diameter 100 mm, height 20 mm. The worker uses the same typed HTTP v2 client; no bpy access on the worker thread.
4. Click Approve this single plan (60 seconds). Confirm the displayed exact name and dimensions. Do not approve any other plan.
5. Click Check approval via loopback within 60 s. Expect APPROVED, no geometry created. Capture the panel (no pairing secrets displayed).
6. Stop and revoke K01. Start a fresh pilot in this window. Repeat with Cancel at the confirmation dialog, and verify state remains pending; stop. Record the result of both positive and negative confirmation tests, then close without saving.
7. Report observed states or errors. Do not report GUI PASS from headless test output.

Limitations: local typed HTTP path only; independent stdio MCP verified separately in headless CI; live Secure MCP Tunnel acceptance not yet established. No live geometry, no release, no production use. For the R2 candidate, the local connection has a fixed 15-minute lifetime; pending plans and approvals expire independently after 60 seconds. Start a fresh pilot after session expiry. The harness exists only in the dedicated Blender process; exiting ends its local listener.
