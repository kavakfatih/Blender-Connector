# K03 Windows x64 headless validation bundle

Version 0.0.13-k03-test. Experimental; not a production add-on or ChatGPT tunnel package.
No GUI, plugin installation, live registration, API key or clipboard required.

- Obtain only the pinned successful CI artifact. Check its outer artifact SHA-256 against the report and the enclosed ZIP against its separate SHA-256 before extraction. Extract to a new dedicated directory, not on top of the K01 R2 pilot.
- In fresh Windows PowerShell 5.1+ without connector credentials, run the verified script from the extracted directory with an existing trusted Blender 4.5.0 or 5.3.1 executable:
  `./Test-K03Package.ps1 -BlenderExe "C:/path/to/blender.exe"`
- The launcher rechecks the exact file allowlist/manifest hashes and launches two new factory headless processes. It never opens or saves a user .blend. No tunnel or general Python/shell MCP tools. The included test harness creates and approves a fixed synthetic plan using a trusted local test entrypoint; that is automated evidence, not human approval.
- The executable defaults to disabled; its test-only opt-in uses --offline-test plus temporary loopback pairing passed only to a child process. It refuses inherited tunnel/connector credentials. No remote/live ChatGPT configuration supplied.
- Expected markers: K02_MEASUREMENT, K02A_REAL_BLENDER_CYLINDER_OK, K02D_REAL_BLENDER_NEGATIVE_CASES_OK, K03_REAL_BLENDER_STDIO_OK, K03_EXTRACTED_PACKAGE_OK. Absence/failure is not a pass.
- Close the temporary test processes; remove the extracted test directory if desired. Existing R2 installation unaffected. Live modeler GUI, launcher and normal ChatGPT acceptance remain K04-gated.
