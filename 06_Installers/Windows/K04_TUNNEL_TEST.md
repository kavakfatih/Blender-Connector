# BC-TEST-014 — K04 controlled modeler candidate

Bundle version 0.0.14-k04-candidate-r2 (adapter version unchanged 0.0.14-k04-candidate). NOT a release or production tool. Do not start a live test without explicit user authorization and successful pinned CI. Verify the GitHub outer artifact SHA-256 and enclosed ZIP SHA-256 against the recorded independent values before extraction. Extract to a new directory C:\BlenderConnector\K04CandidateR2. Do not overwrite R2/K03. Inspect scripts before running; never share restricted API key, pairing token or clipboard contents with ChatGPT/GitHub. Disable clipboard history and synchronization and clear prior history locally. Close the prior dedicated pilot unsaved; do not close other user projects automatically.

## Local GUI gate
In fresh PowerShell with no connector credentials:
```powershell
.\Start-K04GUI.ps1 -BlenderExe "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -LocalPreview
```
N sidebar → Connector. Start empty synthetic K04 pilot (confirm). Create local test plan Ø100×20 mm. Test cancellation first: cancel local approval, pilot must revoke and no geometry appears. Start a fresh pilot, create plan, approve exact preview, click local apply within 60 s. Check displayed measured mm and Frame synthetic cylinder. Stop/revoke and close unsaved. This is actual GUI verification, not a live tunnel.

## Live gate, only after local GUI PASS and explicit permission
Launch fresh GUI without -LocalPreview; separately run `powershell.exe -NoProfile -STA -ExecutionPolicy RemoteSigned -File .\Start-K04Tunnel.ps1` in fresh PowerShell. The launcher clears and verifies the current clipboard using Windows Forms; failure aborts before any tunnel process. History/sync still require manual disable/clear. GUI launcher uses OpenGL to avoid the reported Vulkan device incompatibility. Enter existing tunnel ID, K04-SYNTHETIC consent and restricted runtime key locally. Start pilot and copy temporary local pairing only when prompted; paste into hidden prompt. No auto-enable. Verify exactly four tools in existing authorized test connector (status/plan/operation/apply), no general execution/approval tool. Normal Chat reads status, submits synthetic Ø100×20 plan with UUID, confirms pending, apply before approval must be denied. Approve exact plan locally in Blender; apply within 60 seconds. Read status/result and compare local displayed dimensions, same UUID repeat retains exactly one object. No automatic retry on uncertain response; query operation status, stop if unknown. Cancel/stop invalidates permission; fixed maximum 15 minute session, independent 60 second plan and approval. Stop/revoke in Blender before stopping tunnel with Ctrl+C. Verify calls refused, /readyz inaccessible, no candidate/tunnel processes and env keys absent. Clear clipboard history and close dedicated GUI unsaved. Actual user test only, no CI tunnel credentials.

## Offline package checks
Test-K04Package.ps1 with -BlenderExe runs fixed headless factory tests from extracted package, including frozen EXE. Does not start tunnel or GUI. A successful automated test is not K04 human/live acceptance.
