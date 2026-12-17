# FAZ 05K.05 — K05 technical acceptance record (OPEN)

18 December 2026 (TR). Baseline d29a21e50f1e6f1f005632001606be163bf1569b; verified K04 R2 executable source ba471aa697ca85564accfbd9bdd32cc67d900c18. PR #15 open/draft, 48 commits ahead and 0 behind 05J base 5a11fb2f6bcf7c7bd1f81dc1b278ea31483480d4 before K05 changes. No merge, live launch, credentials, production data or package replacement.

## Evidence matrix

| ID | Criterion | Status and evidence |
|---|---|---|
| K05-01 | Revoked K04 reads denied; no successful mutation | PASS (functional, prior actual BC-TEST-014 status/operation unavailable; apply outcome_unknown, not proof of settled mutation). Earlier headless checks establish unchanged object count after stop. |
| K05-02 | Four K04 runtime/opt-in environment variables absent, named child processes absent, /readyz unreachable | PASS (user-supplied PowerShell transcript recorded in K04 report; not a fresh local observation). |
| K05-03 | Final clipboard history/sync and dedicated unsaved Blender GUI close | OPEN (R2 clipboard helper succeeded before live test; user disabled sync; history and final GUI closure not independently verified). |
| K05-04 | Preserve 05J runtime/installer | PASS (repository compare at baseline: original server.py, bridge.py, add-on entrypoint, desktop client and Start-ReadOnlyPilot.ps1 unchanged). Prior v0.0.10 live 8/8 is historical evidence, not a new rollback. |
| K05-05 | New live 05J rollback | NOT RUN. Use only original verified v0.0.10 artifact 17140477685, pinned 11706d994b03c4b516624c795d82aaa8587ae1fc; fresh factory unsaved scene, v0.0.7 bridge, exact three read-only tools, reject cached write calls, stop/revoke and close. |
| K05-06 | New automated negative regressions | NOT RUN at authoring: legacy exact catalog before/after refresh with synthetic stale K04 env, deny cached writes, reject v4 pairing, headless approved-before-apply revocation with zero objects. No runtime changes. |
| K05-07 | Platform regression | R2 Windows Blender 4.5.0/5.3.1 job 154653783564/154653784167 success, K00 job 154653782948 success, general Windows/Ubuntu success. General macOS cancelled in both runs 50152547197 and 50152556583. Rerun of PR job 154653820029 requested successfully; new result pending. |
| K05-08 | Final acceptance | OPEN until new rollback, required local hygiene and new CI evidence; ONAY 01–03 remain open. |

## Local rollback protocol (BC-TEST-015 proposed)

1. Close only the dedicated K04 Blender window without saving; leave unrelated sessions untouched. Windows Settings > System > Clipboard: disable history/sync and clear history; verify no pairing in current clipboard with the verified R2 Clear-K04Clipboard.ps1 in STA. Do not copy or disclose credentials. Verify named K04/tunnel processes absent and port 8080 not reachable. A process exit is not proof of memory erasure.
2. Reuse the original v0.0.10 package in its separate directory; verify original outer ZIP SHA-256 b2c1c8c13096f9e3146e931544bfec7532da74f3bcc371206106b48d3bf98da0, inner ZIP against original checksum, and extracted EXE/script against the verified inner ZIP. Stop on mismatch. Do not substitute a newly built artifact.
3. Inspect original launcher. It has the known PowerShell 5.1 empty-string clipboard warning and only three environment preflight checks; do not modify the verified package. Use a fresh session with no K00/K01/K04 opt-in, pairing or API-key variables, history/sync disabled. Explicit user permission for the new synthetic connection is required. Open fresh factory Blender 5.3.1 with OpenGL and v0.0.7 read-only bridge. No K04 UI registration, no K04 process.
4. Run original Start-ReadOnlyPilot.ps1 only locally; enter existing tunnel details in hidden prompts. If clipboard warning occurs, independently clear using verified R2 helper, and stop/revoke if clearance cannot be verified. Never send secret values or screenshot of them. Confirm /readyz, refresh existing application catalog; exact connector_ping, blender_connection_status, blender_scene_info. Verify adapter version 0.0.10 and fresh challenge BC-TEST-015-K05; status and synthetic scene only. Old write tools absent; if stale tool is exposed, do not apply; stop and investigate. Actual denied dispatch tested in isolated CI, not by mutating production.
5. Stop legacy bridge; verify reads unavailable, ping still ok. Ctrl+C tunnel, verify env names absent, named processes absent, /readyz unavailable; clear clipboard/history again and close dedicated GUI unsaved. Keep both packages. Record sanitized evidence only.

## Residual limits

No crash-persistent ledger, instant tunnel disconnect proof or general multiplexing guarantee. K04 cooperative expiry is not proof of immediate revocation on network loss; outcome_unknown must be reconciled locally before any new apply. No independent platform approval-dialog observation. No Mac live acceptance. No general production write, render, file or shell permission. Prior R2 launcher and artifacts immutable; any new CI package is unaccepted and must not replace them. Rollback of these K05 test/doc changes: ordinary revert, no force push.

## K05 interim CI evidence — 18 December 2026 (TR)

Pinned test commit `020a6b27bd3cd52593c72615ce4aa877ca0b5f9e`. PR general run [50157995824](https://github.com/kavakfatih/Blender-Connector/actions/runs/50157995824): Windows job 154672965878 and Ubuntu job 154672966512 completed successfully; both raw logs explicitly show the two new rollback tests passing and 154/154 source tests OK. K00 run 50157980235 job 154672913985 completed success (workflow job metadata checked). Dual Blender run 50157980433 both jobs in progress; new explicit revoke-before-apply marker NOT VERIFIED. macOS PR job queued; R2 rerun 50152556583 also queued. No overall all-platform PASS. GitHub artifact metadata independently confirms 05J 17140477685 and K04 R2 17160624742 unexpired and matching the recorded outer SHA256 digests; local extracted files and new live rollback not inspected. K05 remains OPEN. No package replacement or main merge.

## K05 automated gate completed; local clipboard clear confirmed — 18 December 2026 (TR)

Pinned source `020a6b27bd3cd52593c72615ce4aa877ca0b5f9e`. Dual-version Windows Blender run [50157980433](https://github.com/kavakfatih/Blender-Connector/actions/runs/50157980433) completed SUCCESS: jobs 154672913868 (Blender 5.3.1) and 154672914233 (Blender 4.5.0). Raw job logs for both explicitly show `K05_REVOKE_BEFORE_APPLY_OK`, `K04A_REAL_BLENDER_LIFECYCLE_OK`, `K04C_REAL_BLENDER_STDIO_V4_OK`, 154 source tests, frozen entrypoint tests, package/launcher checks and `K04_CLIPBOARD_SYNTHETIC_TEST_OK`. This is actual headless Blender lifecycle evidence on both supported versions, not GUI/live tunnel acceptance.

General PR run [50157995824](https://github.com/kavakfatih/Blender-Connector/actions/runs/50157995824) Windows, Ubuntu and macOS all completed SUCCESS; Windows and Ubuntu logs explicitly show both new 05J rollback-negative tests and 154/154 tests. K00 run 50157980235 succeeded. Earlier R2 rerun [50152556583](https://github.com/kavakfatih/Blender-Connector/actions/runs/50152556583) all three OS jobs SUCCESS. macOS cancellation issue is therefore closed for this CI revision; no macOS live Blender acceptance is claimed.

Local user-supplied PowerShell output on 2026-12-18: current thread STA; `[System.Windows.Forms.Clipboard]::Clear()` followed by an empty `GetFormats($false)` result printed `K04_CLIPBOARD_CLEARED`. This verifies the current clipboard data object was empty at that time, without changing ExecutionPolicy. It does not establish Windows clipboard history was cleared, sync is disabled, or the dedicated K04 GUI has closed. Those remain open. K05 remains OPEN pending these hygiene checks and a fresh, explicitly authorized live 05J read-only rollback BC-TEST-015. No live tunnel was started in this step; no package replacement or main merge.
