# K06e2 — Approved mixed appearance batch candidate

18 December 2026 (TR). Offline Windows Blender 5.3.1 primary, 4.5.0 compatibility. No live MCP, GUI or production scene.

## Execution contract

Separate OfflineAppearanceBatchHost opts in to the K06e1 schemas using BatchLedger's trusted constructor flag. Default K06d ledger/host remains pristine-only; no runtime catalog changed. The new host reuses the isolated background-only unsaved scene, collection membership, object/mesh pointer and ID/revision guards, exclusive users, single active batch, local one-shot hash approval, claim and terminal settlement. Mixed creation, pristine transforms and appearance operations are supported in one bounded eight-step batch. One generated data-linked material and one non-destructive typed modifier per object are supported in either order; replacement, additional modifier stacks, and transforms of already decorated objects are refused. Bevel remains unscaled box only. Material/triangulate use the existing K06e1 constraints.

Before approval it constructs a concrete detached appearance preview with both slots, material and modifier pointer-backed modeled state, expected evaluated local extents, reservation and total reservation. Base world dimensions are explicitly distinguished from evaluated local extents; rotated bevel world extents are not claimed. Each step binds exact before and predicted post-state plus preview hash. The pristine mesh snapshot supplied to K06e1's planner is independently verified from trusted creation evidence; prior decorations are independently read and verified, incorporated into the outer context digest. No supplied remote snapshot/approval. Material generated name checked before prepare and immediately before claim. No remote arbitrary RNA access or callbacks.

Readback verifies exclusively owned generated material/mesh/object, fixed Principled graph types/link, all fixed node input defaults and the approved color/metallic/roughness fields; modifier pointer, exact type and fixed exposed property readback, plus baseline for selected additional geometry-related properties. Existing decoration drift before claim fails closed. Full evaluated topology, extent, volume, source-face mapping or bevel offset are revalidated through K06e1 verifier whenever decorated objects are read; base mesh remains immutable. Modeled-state hash is not a complete audit of every Blender RNA property. Plans and ownership bindings are in memory only. Evaluated geometry read uses the trusted dependency graph and is released immediately.

Base mesh caps remain K06d (8 objects, 2048 vertices, 2048 faces). Extra aggregate reserved evaluated caps: 2048 vertices, 4096 faces, 32768 loops across all owned objects. Bevel reserves 512 vertices, 512 faces, 8192 loops; triangulate reserves predicted faces/loops; other meshes reserve exact base counts. Caps are checked on proposed state before approval and on read before evaluation; actual counts are checked before copying evaluated data. Conservative reservation can reject a batch even if actual evaluated geometry would fit. No hard interruption of Blender: existing 5 s post-return deadline and ledger time budget apply.

Unexpected failure after claim marks outcome_unknown, skips remaining steps and locks process-local hosts, including K06d. Fixture fault is synthetic post-write exception, not an actual transport loss. No automatic compensation, crash persistence, save/load/undo recovery or live local approval UI; K06f and K06g remain gated.

## Verification candidate

Six pure ledger tests cover opt-in/default rejection, approval/replay, exact inputs, base count drift and unknown stop. Real Blender mixed eight-step smoke covers both material+modifier orders, creation and translation, detached preview, actual evaluated readback, replay, aggregate budget rejection, duplicate material and decorated transform rejection, previous material drift, name collision after approval, post-write exception, cross-host lock and baseline-scene cleanup. Test harness only removes synthetic data. Required both Blender versions: K06E2_BLENDER_BATCH_OK, K06E2_BLENDER_FAULT_LOCK_OK, K06E2_BLENDER_CLEANUP_OK. CI pending; no main merge.


## K06e2 offline acceptance — PASS

Pinned source d229d06fac377a2790dbe9d07c3649ee83ad89f5. PR source run 50384489675 all three platforms SUCCESS; Windows and Ubuntu push logs 155445772253/155445772178 and macOS PR log 155445802656 each report 216/216 OK. Windows K00 run 50384479773 SUCCESS. Full Windows dual-version host run 50384479733 both jobs SUCCESS: Blender 4.5.0 job 155445772527, 5.3.1 job 155445772036. Both raw logs confirm K06E2_BLENDER_BATCH_OK, K06E2_BLENDER_FAULT_LOCK_OK and K06E2_BLENDER_CLEANUP_OK, with all eight operation records exactly equal between versions. K06d/K06e1 and prior host regressions remain green.

| Revision | Operation | Evaluated local vertices / faces | Local dimensions mm | Signed volume mm³ |
|---:|---|---:|---|---:|
| 1 | Create box | Base 8 / 6 | 20 × 30 × 40 | — |
| 2 | Translate box (120 mm X) | Base unchanged | 20 × 30 × 40 | — |
| 3 | Assign material to box | 8 / 6 | 20 × 30 × 40 | 23999.9984 |
| 4 | Bevel material box (1.5 mm, 2 segments) | 56 / 54 | 20 × 30 × 40 | 23770.5016 |
| 5 | Create cylinder | Base 128 / 66 | 100 × 100 × 20 | — |
| 6 | Triangulate cylinder | 128 / 252 | 100 × 100 × 20 | 156827.4226 |
| 7 | Assign material to triangulated cylinder | 128 / 252 | 100 × 100 × 20 | 156827.4226 |
| 8 | Create sphere | Base 482 / 512 | 35 × 35 × 35 | — |

Both combination orders passed; no duplicated mesh/material on replay; aggregate reservation failure prevented a third bevel, previous material drift and name collision blocked new claims, duplicate material/decorated transform rejected. Fixture write-then-exception left one earlier applied step, one outcome_unknown step and one skipped step; subsequent host creation refused. This is process-local, not persistent or real response-loss recovery. Cleanup belongs to the test harness, not a remote deletion function. K06e offline gate accepted; K06f recovery/compensation next. No local user-machine launch or live tool exposure. K06g package/live authorization and main merge remain gated.
