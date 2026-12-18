# K06d — Offline bounded multi-operation ledger

Status: offline ledger source PASS at 877858f; isolated real-Blender host Windows offline PASS at ab369a3; fresh macOS source check queued. 18 December 2026 (TR).

The ledger coordinates one batch per local session, with at most eight sequential steps, eight total owned objects, 2048 total vertices and 2048 total faces. These are deliberately conservative pilot limits, not production limits. It accepts only the K06a primitive and K06c transform schemas. Transform object revision is distinct from the scene/collection revision. In the ledger alone no creation-to-transform reference resolution is implemented; the isolated host below binds a created object's UUID to its creation operation UUID.

The trusted host must independently establish the isolated owned collection, scene identity, exact revision and canonical full-state hash, construct a concrete operation preview and predicted post-state, and verify the actual post-state. The ledger checks those supplied contracts, not Blender itself. It must never accept Context objects, preview hashes or settlement evidence from a remote caller. No arbitrary Python, file, socket, MCP entrypoint, bpy or callback.

Each step is prepared and explicitly approved by the local UI against a hash binding batch, step, normalized payload, pre-state, target-state and concrete preview. Approval is one-shot; a claim returns a detached payload once. Subsequent steps cannot start until the previous step is settled. Session lifetime 900 s, preparation/approval/claim windows at most 60 s; future execution host must additionally enforce a shorter cooperative mutation deadline. Main-thread guard; clock rollback fails closed.

Completed steps remain applied. Confirmed current-step rollback stops the batch, preserving earlier commits (partial). Unverified rollback, mismatched post-state, context change after claim, expiration after claim or revocation after claim result in terminal outcome_unknown; all later steps skipped. Status is local-only and detached, available after closure for reconciliation. No retry, rearm, automatic rollback or crash-persistent ledger.

## Acceptance boundary

Pure source unit tests cover sequential claims, replay after completion or in-flight, per-step approval, order, input detachment, expiry/revocation, context and settlement mismatches, verified/unverified rollback, caps, thread and clock guards. CI must run before acceptance. These are simulations of a trusted host contract, not actual Blender transactions. Next gate: implement trusted snapshot construction, actual isolated collection/geometry transaction executor, real Blender fault injection and rollback verification before MCP exposure. K04/05J verified packages and runtime unchanged. No main merge.

## Source ledger evidence

Pinned 877858fda715afe2bc03454e37280184910401e0: push connector tests run 50175170247, PR connector tests run 50175184141, Windows K00 run 50175170238 and dual Windows Blender host run 50175170266 all concluded success. Source suite contains 198 tests including 14 ledger tests. This is not evidence for the new host below.

## Offline Blender owned-collection host candidate

New offline_batch_host.py is deliberately unregistered, unsaved background-only, single-scene with scale_length=1. It creates a fresh collection after validating the bounded batch. A single active batch is supported in the process. Created objects use the creation operation UUID as their object identifier, initial object revision 1; transform operations must state that identifier and current per-object revision. The host binds actual object and mesh datablock pointers, tags, exclusive links, users, allowed mesh topology, transform channels, identity and revision. It rejects extra collection members, nested/shared/linked data, parents, children, animation/modifiers/constraints, non-XYZ rotation and delta transforms. No arbitrary deletion, remote callback, file, render, or MCP surface. Existing scene objects are not selected or changed.

Before approval, the host predicts canonical float32 Blender coordinates and channels, binds modeled state and geometric preview to one-shot approval, re-reads context before claim, and reads actual mesh topology and transforms after apply. The preview measures mesh-vertex world extents, not the conservative rotated bounding box for non-box solids; every resulting world vertex is checked at 0.01 mm tolerance. Exact state digest covers modeled geometry/topology/names/revisions/transforms, not every Blender property. Unexpected float storage boundary failures are rejected. No-op transforms still increment revisions. Context drift before claim blocks subsequent writes; failed or ambiguous apply locks process-local host creation/execution, preserves unknown evidence and skips subsequent steps. The five-second apply budget is detected after the synchronous operation, not a hard interrupt. No automatic compensation, persistent crash recovery, live approval UI or actual transport response-loss handling; K06f remains required. Test-only fault injection simulates write followed by missing completion, not an actual network failure. Cleanup is explicitly test harness only.

Headless CI candidate exercises eight ordered operations covering four primitives and translation/rotation/scale, exact replay rejection, name collision, stale pre-claim state, foreign members, synthetic post-write failure and no rearm; compares factory objects and cleanup. Evidence markers K06D_BLENDER_BATCH_OK, K06D_BLENDER_FAULT_LOCK_OK, K06D_BLENDER_CLEANUP_OK must be seen in both pinned Blender versions before offline acceptance.


## K06d Windows offline host acceptance — PASS

Pinned source ab369a31d42180e3455a7c5b225d1b27bb94a0a1. Dual Windows host run 50381251166 completed SUCCESS for both Blender 4.5.0 (job 155434291940) and 5.3.1 (job 155434292473), including all prior host regressions. Both raw logs confirm K06D_BLENDER_BATCH_OK, K06D_BLENDER_FAULT_LOCK_OK and K06D_BLENDER_CLEANUP_OK. Windows and Ubuntu general push jobs 155434292358 and 155434292971 each report 198/198 tests OK; K00 run 50381251256 successful. PR run 50381262680 Windows/Ubuntu successful; macOS job 155434333348 queued at evidence capture: fresh macOS source run not yet accepted. No live MCP or local user-machine execution.

| Operation | Measured world dimensions in mm, both versions |
|---|---|
| Box | 20.0000 × 30.0000 × 40.0000 |
| Cylinder | 100.0000 × 100.0000 × 20.0000 |
| Cone | 50.0000 × 50.0000 × 40.0000 |
| UV sphere | 35.0000 × 35.0000 × 35.0000 |
| Translated box | 20.0000 × 30.0000 × 40.0000 |
| Rotated cylinder | 100.3694 × 90.8988 × 77.6050 |
| Scaled box | 30.0000 × 22.5000 × 40.0000 |
| Rotated UV sphere | 34.9057 × 34.8046 × 34.8791 |

Fault fixture: post-write failure leaves the attempted operation outcome_unknown and next step skipped; replay and new host are refused. Cleanup markers prove only test-harness cleanup, not a host rollback implementation. Exact float32 boundary inputs may be conservatively rejected (e.g. Euler ±360 degree storage rounding); harden this at the next offline gate. The 5-second deadline is not a hard interrupt. K06e remains offline; K06f recovery and K06g package/live authorization required. No main merge.
