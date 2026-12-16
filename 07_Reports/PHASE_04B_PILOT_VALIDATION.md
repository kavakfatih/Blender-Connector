# FAZ 04B — Windows pilot build evidence
Date: 2026-12-16. Source commit: 2c6b41055c17056311d61cd53324f954b6e559cb. Pilot v0.0.7.
- Windows job 153517353092: 42/42 OK (4.178 s).
- Ubuntu job 153517353886: 42/42 OK (1.449 s).
- macOS job 153517353884: queued at observation.
- Pilot job 153517353385: official Blender archive checksum verified; real headless Blender 4.5.0 smoke succeeded. Raw result: REAL_BLENDER_SMOKE_OK 4.5.0 {"scene":"Scene","objects":3,"names":["Cube","Light","Camera"]}.
- Windows pilot job 153517636021: 42/42 OK (4.078 s), PyInstaller build, frozen diagnostic self-test, ZIP packaging, artifact upload all successful.
- Artifact ID 17012657207, 11586046 bytes; not expired at observation. Outer GitHub artifact SHA256: 2fde04991f8606c948ec828f9aafc6143888decb371a6e222a1c09e484f2f8fd. Inner pilot archive checksum is supplied in the artifact, not independently downloaded/verified here.
- Download: https://github.com/kavakfatih/Blender-Connector/actions/runs/49824978669/artifacts/17012657207
- CI: https://github.com/kavakfatih/Blender-Connector/actions/runs/49824978669 ; https://github.com/kavakfatih/Blender-Connector/actions/runs/49824978584
- Remaining: real Windows graphical Blender and desktop UI, pairing and scene check, disconnect behavior. Unsigned private pilot; user/IT approval before execution. No ChatGPT MCP invocation or scene mutation. No production release, no merge, ONAY 01–03 pending.
- User checkpoint: PILOT_TR.md steps. Use synthetic default scene only; no tokens or company data in chat. Stop bridge, disable/remove add-on, close desktop and delete extracted folder for rollback.
