# FAZ 05K.02a — K01 local authorization policy candidate

K00 real personal normal Chat feasibility passed (BC-TEST-011); closeout health/environment passed, independent child exit/clipboard and separate ChatGPT approval UI not observed. No new local run. Existing v0.0.7 bridge and v0.0.10 read-only adapter unchanged. K01a is an isolated policy module with no bpy, socket, HTTP, file write, network exposure or geometry. No new tool is advertised. This is not K01 acceptance.

Policy: disabled default; trusted local host supplies validated scene/collection UUIDs, revision and safe flag, with dedicated synthetic context binding. Only creating thread may operate. Session UUID is required for plan; operation ID is UUIDv4, same ID+canonical payload+revision replay is stable, changed content conflicts. One pending/claimed operation; 128 total records per session, no eviction. Plan expires in 60 s; local approval binds displayed SHA-256 and starts a fresh 60 s deadline. Claim consumes approval before mutation, returns payload once; subsequent claims return no executable payload. Failed or uncertain completion never retries same operation. Scene/collection/safety mismatch revokes; revision drift invalidates pending/approved operation. Local stop/restart clears authorization; old IDs cannot apply in new session. Explicit integer/float and ASCII validation; no NaN/Inf/bool; dimensions 1–1000 mm.

Design decisions: start with isolated state machine to test the trust boundary before wiring Blender. Trusted host context must never be copied from remote JSON. Owner thread check is supplementary: Blender integration must construct the gate on main thread and enforce actual scene ownership. Pending plan expiry and approval expiry are separately 60 seconds. Uncertain completion is conservatively non-retryable for the same ID; host must also lock further writes on uncertain scene outcome in integration. No actual geometry or measured result yet. A future bridge must validate current context immediately before claim, execute synchronously on Blender main thread and never expose approve_local/finish_local. Local UI must revoke on load/switch/stop/unregister and block undo/save/multiwindow context changes where identity cannot be proven. Revision tracking, scene selection, HTTP framing/token/host checks, old-bridge rejection, adapter protocol and real Blender tests remain open.

| Evidence | Status |
|---|---|
| 11 isolated policy unit tests + existing regression | NOT RUN at commit |
| Trusted Blender scene binding / UI approval | NOT IMPLEMENTED |
| Strict HTTP transport / compatibility / remote allowlist | NOT IMPLEMENTED |
| K01 full negative acceptance | NOT RUN |

Command: python -m unittest discover -s 05_Tests -v. Rollback: revert this source-only commit; no package, configuration, add-on registration or runtime entrypoint changed. Main unchanged. No local user action required for offline development.

## K01a CI evidence and K01b implementation

K01a Windows CI 50120027001, pinned 21dd1bef1bfd34627f34a879b4e8125a5416d472: 89 source tests (all 11 gate tests), 9 frozen K00 repeats, packaging and parser PASS; verified from job 154539424333 logs. This is isolated policy evidence, not full K01 acceptance.

K01b candidate: separate unregistered Blender pilot host creates only a new empty scene/collection from explicit local invocation in an unsaved single-window context; validates identity, empty topology and units on each request; strict complete-frame HTTP v2 parser/dispatch with fixed allowlist, auth/Host, duplicate/framing/size/JSON checks. No socket wiring, local panel, lifecycle handlers or geometry apply; v0.0.7 and v0.0.10 entrypoints unchanged. New offline parser tests and real headless smoke script; new CI and smoke NOT RUN. Current revision fixed at zero; changes invalidate context instead of tracking geometry. Receiver must enforce deadline and trailing-byte behavior; lifecycle revocation between polls and actual Blender tests still pending. Rollback: revert K01b commit, no installation or runtime registration.

Commands: python -m unittest discover -s 05_Tests -v; blender --background --factory-startup --python-exit-code 1 --python 05_Tests/k01_blender_smoke.py. The second command has not run. K01 acceptance remains OPEN.

## K01b intermediate CI and K01c transport

K01b parser candidate commit 19d5552828c2feac93499a4fe5c849ff6864b430: Connector tests run 50120980089 Ubuntu job 154542747613 logs confirm 96/96 PASS including 7 new parser tests. Windows evidence for this commit was still pending when checked.

K01c experimental unregistered TCP receiver: loopback ephemeral port, random bearer, main-thread polling, 8 clients, 2 s deadline, bounded frame, stop/revoke and per-tick context check. Explicit candidate v2 half-close contract (client shuts down write side before dispatch) rejects delayed trailing bytes; not compatible with the current v1 HTTP client, so no adapter wiring yet. Five real TCP tests with fake trusted host, no Blender mutation. Dedicated Windows 4.5.0 baseline headless workflow with official checksum and K01 smoke; target 5.3.1 still needs verification. New tests/CI pending; no installed or advertised runtime, no production scene, no main merge. Remaining: lifecycle handlers/UI, real headless result, adapter compatibility, revision and geometry ownership before K02. Revert this commit to remove receiver and workflow.

## K01c final CI and K01d candidate

K01c pinned 234f18b594a4cd6f4f0b95594fa6df9cd0f3b109: Windows host run 50121387249 job 154544189902 PASS 101 source tests and real Blender 4.5.0 K01B_REAL_BLENDER_HOST_SMOKE_OK. Connector tests 50121387221 Windows/Ubuntu/macOS PASS; Windows K00 run 50121387202 PASS 101 source / 9 frozen. K01b Windows 96 source / 9 frozen PASS (50120980113); general regression all three OS PASS (50120980089). No GUI or 5.3.1 acceptance.

K01d candidate: explicitly registered separate local Blender panel; start new empty unsaved pilot, stop/revoke, local confirmation dialog captures session/operation/hash and exact preview; 60 s gate expiry; no remote approval or geometry. Lifecycle callbacks load/save/undo/redo pre, Window.scene message bus and per-tick context verification; unregister removes timer/handlers. Unknown outcome locks new plans and rearming the same gate; explicit fresh host/scene required for recovery. Three policy tests and separate real Blender loopback TCP/lifecycle smoke added; CI pending. Callback invocation in smoke is not proof of actual event delivery or GUI click; short-lived per-request TCP cannot detect tunnel disconnect, so dedicated session lease/adapter integration remains open. Current read-only entrypoint unchanged; no package or install. No pairing UI yet. Revert this commit to remove K01d candidate. K01 overall remains OPEN.

## K01d intermediate evidence and K01e hardening

K01d pinned cdd2eba95983d815d93c6c61b55cf4d25d1c1155: Ubuntu Connector tests run 50122201408 job 154547034383 logs confirm 104/104 PASS including three new gate tests. Windows and real Blender evidence pending when checked.

K01e hardening: fix immediate timer restart after stop; reject exponent-overflow nonfinite JSON; add 60 s local inactivity lease (only authenticated successful v2 request renews; expiry closes listener, pending sockets and revokes). This bounds loss-of-contact risk but is not proof of immediate tunnel disconnect; future adapter must support heartbeat and explicit revoke on shutdown. New tests for lease expiry and unauthorized renewal, expanded real Blender smoke for fresh session/old operation rejection and actual scene switch via poll. Test results pending. Same isolated candidate, no geometry, no installation or main merge. Rollback: revert this commit.

## K01d Windows lifecycle failure / diagnostic

K01d Windows source 104/104 (job 154547034667), all 3 OS regression PASS (50122201408), K00 Windows workflow 50122201495 PASS. Dedicated Windows Blender 50122201541 FAIL: baseline host smoke passed but lifecycle smoke at bpy.ops.connector.k01_start() returned K01 start refused. Root cause not yet proven. Added bounded local-only start-phase/error-class diagnostics, no tracebacks or secrets, to distinguish scene binding, listener, subscription, timer. K01 remains OPEN; no GUI/local install.

## K01f message bus compatibility repair

K01e 106/106 Windows source PASS (50122507512); real lifecycle smoke still FAIL (50122507251). Diagnostic commit edf397a, Windows run 50122724882 job 154548877584: 106 tests and baseline real Blender 4.5.0 host smoke PASS, lifecycle smoke FAIL with explicit scene_subscription: TypeError. Candidate repair: replace bound method notify=self.stop with module-level Python function and runtime argument; ensure transport stop even if msgbus cleanup fails; test stale notification and token across restart. TypeError location proven, exact API cause inferred until retest. No reduction in fail-closed behavior; per-tick context check retained. CI pending; K01 OPEN. Rollback: revert fix commit.

## K01f verified repair and K01g fail-closed hardening

K01f aa7ec552d14f7b7e7b2e121d8fedb914f1e919ca: Windows K01 run 50123238606 job 154550693937 completed SUCCESS, log 106/106 and K01B_REAL_BLENDER_HOST_SMOKE_OK 4.5.0, K01D_REAL_BLENDER_TCP_LIFECYCLE_OK 4.5.0. Callback change fixed observed startup failure; real headless TCP, trusted local approval entrypoint, stop/restart, old token/operation rejection, stale callback isolation and actual scene switch by poll exercised. Not GUI event-delivery evidence, not target 5.3.1, not MCP or geometry.

K01g security review: listener now requires valid locally bound host at start and on every poll, including already-revoked host; lease validity also checked before local pending/approve, not just timer. Revoke closes pending sockets and clears token even if local context was invalidated earlier. Three additional unit tests and expanded real Blender smoke for pre-poll local revocation/lease expiry. CI pending, no local user action or registration in accepted v0.0.7. K01 remains OPEN. Next: typed v2 client and old bridge compatibility, actual GUI/target-version acceptance. Revert this commit for rollback.

## K01g evidence / K01h candidate

K01g 3086e97: Windows run 50123670186 job 154552198283 SUCCESS, 109 tests and both real Blender 4.5.0 smoke markers PASS; general 50123670080 all three OS PASS; Windows K00 50123670230 SUCCESS.

K01h v0.0.12-k01 candidate: separate opt-in stdio adapter and typed v2 client; explicit local pairing/protocol, half-close, bounded response/time, no redirect/fallback/retry; exact response schema; local hash omitted from MCP. Only status/plan/operation; apply and approve absent; plan write annotation with conservative idempotent=false. Five source tests; CI pending. Existing read-only runtime unchanged. Real stdio-to-Blender and legacy bridge rejection next. No geometry or install; K01 OPEN. Rollback revert commit.

## K01h unavailable CI diagnostics / K01i real MCP smoke

K01h pinned 85f75726614c9421d8bbaa6d2c67834ee013f9d5: Windows host 50124747992 failed twice; K00 50124748066 failed; general 50124748038 Windows/Ubuntu jobs failed when checked. GitHub returned steps=null and log retrieval HTTP 404 BlobNotFound, including rerun job 154556462434. Failure cause not established; not classed as test/code failure or PASS without evidence.

K01i candidate: real Windows headless Blender + external Python stdio MCP child + actual loopback v2, no geometry. Smoke covers disabled opt-in, status, plan, identical replay, conflict, wrong scene, local-only approval/status, absent remote apply/approve, stopped listener, actual old v0.0.7 bridge rejection and unchanged factory objects. Child secrets not printed. Added adapter path CI trigger and private client route/body guard plus unit test. New CI pending. No user installation, tunnel or GUI validation, 5.3.1 not tested. K01 remains OPEN. Revert commit for rollback.

## K01i CI startup blocker / local verifier

K01i CI failure diagnosis (acd9d592): Windows host 50125319483 completed failure in ~3 s (18:23:06–18:23:09 UTC); general and K00 runs also failed, job steps absent, direct step API returns [] and logs HTTP 404 BlobNotFound. Commit check-runs endpoint reports annotations on failed jobs, but annotations endpoint is denied by the current connector. This supports a pre-test CI startup blockage; exact cause (billing, runner, policy, other) not verified. No actual test failure trace available. Do not repeatedly rerun or alter billing. User can inspect Windows host job annotation. Added source-only Windows verifier (06_Installers/Windows/Test-K01Source.ps1) for a clean dedicated checkout, explicit existing Python and Blender executable, scrub inherited pairing/API keys in process during tests and restore afterwards, factory headless/no autoexec, no tunnel, no install, no production files. This script itself is not executed/validated yet. K01h/i remain OPEN, last verified K01g 3086e97. Rollback revert this documentation/script commit.

## Confirmed CI account gate / Windows verification route

2026-12-17 — CI blocker confirmed from user-supplied GitHub job 154557992634 annotation: the job was not started because recent account payments failed or the spending limit needs to be increased. Thus the observed job did not execute the K01 tests; the precise account-side payment versus budget condition is not distinguished. No billing changes or additional paid CI runs requested. Keep private repo and draft PR #15 unchanged; use clean isolated Windows worktree at this revision for source/headless checks with existing Python and Blender 5.3.1, using Test-K01Source.ps1. Local verification is pending, not PASS. Last verified K01g 3086e97; K01h/i and K02 acceptance remain open/blocked respectively. CI packaging and live GUI/tunnel acceptance are separate. Documentation-only update with [skip ci].

## K01i real MCP evidence and K01j target-version matrix

User made repository public; visibility confirmed through GitHub API. Rerun of pinned acd9d59 K01i: Windows host 50125319483 job 154564543055 SUCCESS, 115/115 source tests and K01B_REAL_BLENDER_HOST_SMOKE_OK, K01D_REAL_BLENDER_TCP_LIFECYCLE_OK, K01H_REAL_BLENDER_MCP_V2_OK on Blender 4.5.0. Windows and Ubuntu general jobs PASS; macOS still running at check. K00 regression 50125319460 job 154564578382 PASS 115 source / 9 frozen tests. This resolves prior CI startup blockage. Current branch filename scan (114 blobs) found no obvious credential/CAD extensions, but not a full content/history or log audit. K01 remains OPEN for actual GUI/tunnel and target version. Add Windows matrix for 4.5.0 and 5.3.1 pinned archive from official release server, verified against official checksum and executable version; no fallback if target archive unavailable, target availability not independently established. CI pending. No production scenes or geometry, no local install, revert workflow commit to roll back.

## K01j target matrix PASS / K01k actual lifecycle events

K01j 12d2092: Windows matrix run 50127607726 SUCCESS both jobs (4.5.0:154565993043; target 5.3.1:154565992635), official checksum/version gates and 115 source tests plus all three real Blender Host/TCP/MCP v2 smoke markers PASS on each. K01k adds actual save_pre/load_pre event exercise via temporary synthetic save-copy/open operators, checks listener/token/session revocation and saved-file and legacy bridge start refusal. No user file or geometry mutation; temp synthetic file only, deleted by test. CI and local script include test. Actual undo/redo event, GUI and live tunnel not established; K01 OPEN. Revert commit for rollback.

## K01l local GUI acceptance harness

K01l adds source-only GUI acceptance harness (05_Tests/k01_gui_acceptance.py and 06_Installers/Windows/K01_GUI_ACCEPTANCE.md). Explicit fresh factory GUI launch only, no auto arm, no install, no clipboard or tunnel/keys. Local fixed plan and status requests use verified v2 client on worker; bpy/approval remain on main thread; results discarded on old/stopped runtime. Actual GUI button confirmation and cancel require user observation. Harness not executed yet; no GUI PASS. K01k save/load CI pending at authoring. No geometry or K02 transition. Revert commit for rollback.

## K01m direct operator refusal and undo/redo

K01k actual event CI verified: run 50128081520 jobs 154567658643 and 154567659784 success, 115 source and K01K_REAL_BLENDER_SAVE_LOAD_EVENTS_OK on 4.5.0 and 5.3.1. K01l regression run 50128376582 both Windows Blender versions success, K00 50128376629 success. K01m adds headless test of direct approval operator EXEC with valid hidden values but no captured dialog preview (must cancel; pending unchanged), plus actual undo/redo operator smoke where supported, with explicit NOT_AVAILABLE markers rather than false pass if headless poll unavailable. No geometry, user file or external service. GUI cancellation is required, not optional. CI pending; K01 open for GUI and live tunnel. Revert commit for rollback.

## K01m verified and next local gate

K01m verified at 7749d3d3ff70ce65189051aa54047338ce571414: run 50128912981 jobs 154570604235 (5.3.1) and 154570604291 (4.5.0) completed SUCCESS; 115 source tests each, host/TCP/MCP/save-load smoke markers and both K01M_REAL_BLENDER_UNDO_OK and K01M_REAL_BLENDER_REDO_OK on each version. Direct approval EXEC without captured preview cancelled and left plan pending in lifecycle smoke. General Windows/Ubuntu PASS; macOS queued at check; K00 50128912434 PASS. K01 offline automated evidence complete for the current tests; genuine local confirmation/cancel and actual Secure MCP Tunnel are not yet tested. Next required step is user-operated GUI acceptance in a fresh factory Blender process at pinned 7749d3d; no installation or API credentials required. Do not automatically approve or infer GUI PASS. Geometry disabled; no K02 transition or main merge. Documentation-only [skip ci].

## BC-TEST-012 partial result / K01n correction

BC-TEST-012 user GUI observations on 7749d3d Blender 5.3.1: initial factory panels visible; pending Ø100x20 mm K01_GUI_Preview in empty BC_K01_Pilot; positive local approval and loopback APPROVED in BC_K01_Pilot.001, no geometry; PASS positive. Negative screenshot BC_K01_Pilot.006 shows pending and empty collection but loopback unknown_operation; negative acceptance incomplete. Source review identifies test harness replacing its stored UUID on every Create click, including a busy or unsuccessful subsequent request, which can explain mismatch; exact click sequence unknown. K01n fixes one stable UUID per runtime with explicit replay only, no automatic retry, never adopts unknown operation; three regression tests added. No change to gate/geometry permissions. Retest negative GUI on verified new revision; CI pending. No screenshots or personal data committed. K01 OPEN; no main merge. Rollback revert commit.

## BC-TEST-012 negative PASS / K01o tunnel preparation

BC-TEST-012 negative retest on original 7749d3d: user screenshot BC_K01_Pilot.010 shows pending, loopback Observed state: pending and empty owned collection; cancellation behavior PASS on that revision. Positive also PASS. K01n a072057 Windows run 50131770287 both Blender versions SUCCESS, 118 tests incl 3 identity regressions and all six headless markers. Revised GUI harness not manually exercised; no claim of new GUI regression pass. K01o prepares separate plan-only live tunnel candidate: explicit local pairing clipboard operator, existing restricted tunnel workflow, local secret prompt, syntax check, frozen adapter and real Blender chain tests, hash bundle. Clipboard history/sync must be disabled/cleared locally; no secrets in repo or chat, no geometry/apply. CI and live test pending. No K02 acceptance/main merge; rollback revert commit.

## K01o verified Windows package

K01o 05bd8e0 verified: Windows CI 50132550231 both jobs 154583510918 (4.5.0), 154583511355 (5.3.1) SUCCESS. 118 source tests + 6 frozen adapter tests each; all six headless smoke markers, repeated MCP v2 marker with frozen EXE, launcher syntax and packaging PASS. Artifact 17152751017 BlenderConnector-K01-Windows-v0.0.12, outer artifact SHA256 cd1fdfb1b7b8ec8be52daef849df0a0434bf317841d0386df2a04c7b272dfdd8, not expired. Inner ZIP hash supplied alongside ZIP, verify locally before extraction. K00 50132550320 success. No live tunnel or new GUI pairing test executed. Next user downloads verified artifact and starts dedicated factory Blender, then explicit local plan-only tunnel acceptance BC-TEST-013. No geometry or remote approval; K01 remains OPEN. Documentation-only [skip ci].

## BC-TEST-013 partial result / K01p R2 session lifetime

BC-TEST-013 live partial PASS on v0.0.12: normal chat discovered exactly three K01 tools, real status returned revision 0, real plan call returned pending for BC_TEST_013_Cylinder Ø100x20 mm. User reported local approval; subsequent real operation_status returned unavailable, so remote readback not proven. Prior initial status unavailable also observed. 60-second transport expiry is a plausible cause, not confirmed. User approved separating connection lifetime and operation approval. K01p R2 uses fixed absolute local 900-second session (no remote renewal), independent 60-second pending/approval unchanged, same stop/context checks. One new boundary unit test, existing renewal test now verifies no extension, real TCP smoke tests approval expiry while session remains readable; no geometry, no remote approval. Adapter unchanged v0.0.12-k01; distinct R2 bundle and extraction directory preserve prior package. CI pending; actual live retry and cleanup required. Revert commit for rollback. No main merge.

## K01p R2 verified bundle

K01p R2 verified at 5aa7426: Windows run 50136739023 jobs 154598201747 (4.5.0) and 154598202349 (5.3.1) SUCCESS; 119 source + 6 frozen tests each, all six headless markers and frozen MCP repeat. Independent approval expiry TCP regression passed. Artifact 17154482139 BlenderConnector-K01-Windows-v0.0.12-r2, outer SHA256 a1c6a87ec3e5255b1b1de1fa2cfd560669ed35edd1a56595056f5764a03b48c3; verify inner ZIP against supplied hash locally. User reports old tunnel stopped and Blender closed; process/env/clipboard cleanup not independently verified. BC-TEST-013 remains open pending R2 live approval readback and revoke/cleanup. No geometry, no main merge. User wants new chat at K02 only after K01 acceptance. Documentation-only [skip ci].

## BC-TEST-013 R2 actual live functional acceptance

BC-TEST-013 R2 live functional PASS, 2026-12-17: user opened dedicated unsaved Blender 5.3.1 GUI (Connector tab visible), started local pilot and existing Secure MCP Tunnel. Normal ChatGPT discovered exactly status/plan/operation tools. Actual status returned revision 0; actual plan returned pending, preview BC_TEST_013_R2_Cylinder Ø100x20 mm; user confirmed local approval; actual operation_status returned approved for the same operation and preview, revision 0. After user clicked Stop and revoke K01, actual status and operation_status both returned unavailable. This is functional live readback/revocation evidence; no geometry/apply exposed. User PowerShell reports False for CONTROL_PLANE_API_KEY, BLENDER_CONNECTOR_K01_PAIRING, BLENDER_CONNECTOR_K01_PLAN, BLENDER_CONNECTOR_TUNNEL_REINIT. /readyz command pasted without result, so endpoint shutdown, child-process exit and clipboard history clearance not yet verified; closeout remains open. No secrets, session/scene IDs or screenshots committed. R2 CI evidence above. K02 not started; no main merge. Documentation only [skip ci].
