# K03a — distinct Windows headless validation package candidate

2026-12-17. Baseline K02 offline PASS (684b33a; documentation head 79b9938). Draft PR #15. K03 remains OPEN.
- Separate Windows x64 frozen test EXE, default disabled, explicit test-only flag and ephemeral loopback pairing; reject inherited tunnel credentials, no reinit or live plugin registration. Existing K01 entrypoint unchanged.
- Source/frozen entrypoint tests and actual headless Blender external stdio child over loopback including denied apply, local trusted test approval, response loss, status reconciliation and repeat. No GUI/human approval claim.
- Exact package file allowlist, source commit and SHA-256 manifest, separate inner ZIP checksum, fresh extraction validation, PowerShell 5.1+ launcher with file hash checks and fixed factory headless scripts. No general-purpose MCP execution. No installation or live tunnel. Existing R2 artifact remains untouched.
- K03a CI NOT RUN at authoring. Verify new source tests, EXE tests, dual Blender matrix, PowerShell launcher from extracted package, artifact digest. K04 will require separate GUI-capable host/runtime and local approval path; no live EXE registration here. Rollback: revert candidate commit; no local changes.

## K03b integrity and repeatability hardening

Add six source-only package tests (dummy executable, exact member roundtrip, no overwrite, traversal/extra/duplicate rejection, outer and inner hash corruption rejection); run actual PowerShell negative cases for unexpected files and inherited credentials before launching Blender. Explicitly prevent Python bytecode generation in both packaged harnesses; exercise extracted launcher twice, check temporary environment removed. No package/runtime installation or live tool. New CI pending; K03a result not yet verified at authoring. Revert K03b to roll back.
