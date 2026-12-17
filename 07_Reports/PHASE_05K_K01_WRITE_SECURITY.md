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
