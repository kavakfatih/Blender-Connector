# K02a — offline cylinder candidate

2026-12-17. Baseline e6140445bab614b0f5561b6894c1afa9156e7842; PR #15 draft; K01 R2 accepted. This is NOT K02 acceptance or a release.

## Design
- Separate headless-only K02Host, inheriting K01 scene creation and approval policy without changing the registered K01 runtime. No MCP registration, no GUI, no transport wiring or installation. A future separately versioned adapter must implement the typed blender_apply_operation contract and remain unavailable to live Chat until K04.
- One successful object per fresh synthetic pilot/session; original scenes untouched. 64 segments, two caps, 128 vertices, 192 edges, 66 faces. METRIC scale 1, centered at origin, identity transform, axial Z, millimetres converted to metres. Check topology and all world-space vertices, tolerance 0.01 mm. This is a faceted Blender mesh, not analytic CAD B-rep.
- Separate local 900 s absolute lifetime and existing 60 s plan/approval windows. Gate claims before mutation. Object and operation UUID, committed revision 1, terminal replay returns the same measured result. No name suffixes; reject object/mesh names already present globally. Unexpected context changes revoke; no arbitrary execution.
- Bounded synchronous operation with cooperative 1 s checkpoints, not a hard preemptive Blender timeout. Failure removes only references created by this transaction; failure/uncertainty locks the gate even after rollback, never automatically retries. Rollback uncertainty revokes. No global undo.
- Keep the existing verified R2 artifact; stop republishing under its old version name while candidate code is on this branch. Retain K01 source/frozen regressions and add K02 headless smoke to both Windows version matrix jobs.

## Evidence
- Source mathematics: four tests for dimensions, manifold winding, invalid vertices, input bounds. NOT RUN at commit.
- Real factory headless: approval refusal, geometry and dimensions, UUID and replay, old scene preservation, collision, scale invalidation, expiration, post-link failure cleanup and injected execution timeout. NOT RUN at commit.
- Remaining: independent CI log evidence on both versions; deeper rollback-failure/ownership and context-change cases; typed offline MCP apply client/adapter and response-loss integration, no live exposure; local GUI/normal chat acceptance explicitly deferred to K04.
- No user machine, production scene, secrets, main merge or new package touched. Rollback via revert of candidate commit; historical R2 artifact unchanged. Clipboard and final prior Blender GUI closure remain unverified.

## K02a first CI failure / K02b correction

K02a ef091144: Windows host run 50142332355, jobs 154617703993 (5.3.1) and 154617704389 (4.5.0) failed at source unittest; target job log confirms ModuleNotFoundError: bpy while importing test_k02_geometry, 120 discovered / one import error. No headless or frozen step ran. K02b loads pure candidate modules through a test-only package namespace, following existing K01 transport tests; rounds reported measurements to 0.0001 mm (acceptance tolerance remains 0.01 mm) to avoid float32 display noise and revalidates before plan rejection. No assertion of repair until new CI. Revert K02b to roll back.

## K02c — typed offline MCP contract

K02b Windows general regression job 154618595738 (run 50142587082) log: 123/123 source tests PASS including all four new geometry mathematics cases. Ubuntu job succeeded, remaining Blender matrix/frozen and macOS pending at this check. K02c adds an explicitly injected, non-entrypoint K02Client/K02Adapter with strict apply response validation and conservative write annotations. K01's exact three-route whitelist remains default; no environment binding, package or live plugin changes. No auto retry; missing/malformed apply reply becomes outcome_unknown; status read reconciles. Six source tests, real headless loopback TCP + in-process MCP JSON-RPC smoke with deliberate post-commit response loss; new CI NOT RUN at authoring. Not an external stdio/frozen/GUI/live acceptance. Revert K02c for rollback.

## K02b headless proof / K02d additional negative cases

K02b b4d3b626: Windows host 50142587036 jobs 154618595077 (4.5.0), 154618595489 (5.3.1) SUCCESS, logs confirm 123 source tests and 6 frozen K01 repeats on each, all K01 smoke markers and K02A_REAL_BLENDER_CYLINDER_OK on both versions. K00 regression job 154618594892 PASS 123 source/9 frozen. Thus actual measured single cylinder, idempotent apply and rollback/timeout checks passed at K02b, not merely mock. K02c general Windows/Ubuntu jobs succeeded when checked; full matrix pending. K02d checks linked-library refusal and explicit post-removal identity, adds real headless cases for new session/unique object IDs, wrong session/revision/hash, exact plan replay, mesh collision, scene switch, root object injection, expiry before approval, injected unconfirmed rollback and unauthorized real TCP apply. Injection is not an actual Blender remove failure. New CI pending. No live registration, no K03 package, no main merge. Revert K02d for rollback.

## K02c actual response-loss proof / K02e final hardening candidate

K02c df14f11a: Windows run 50143067316 jobs 154620294240 (4.5.0), 154620294278 (5.3.1) SUCCESS. Both logs confirm 129 source + 6 frozen K01 repeats, all K01 markers, K02A_REAL_BLENDER_CYLINDER_OK and K02C_REAL_BLENDER_TCP_MCP_RESPONSE_LOSS_OK. K00 job 154620293232 129 source + 9 frozen PASS. This proves actual bpy creation and real TCP response-loss/reconciliation with in-process JSON-RPC on both versions, not a new stdio EXE or live Chat. K02d matrix pending when checked. K02e bounds signature enumeration by exact vertex/edge/face/loop counts, fails closed on context exceptions, returns the already-settled commit view rather than rechecking and misreporting an expired session after commit, corrects offline tool descriptions, adds actual mesh-coordinate tamper test and explicit sanitized dimension/topology evidence in logs. New CI pending. Revert K02e for rollback.
