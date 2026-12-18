# K06f1 — Verified current-step compensation / recovery candidate

18 December 2026 (TR). Offline Windows host for Blender 5.3.1 and 4.5.0. No runtime MCP, local launch, production-scene operations or main merge.

## Safety contract

Separate OfflineRecoveryBatchHost inherits the isolated K06e2 mixed host; previous K06d/K06e2 hosts retain fail-closed behavior. The local operation preview binds the recovery policy and bounded pre-claim datablock inventory digest into the same existing one-shot approval. It checks that digest again before approval and claim. Inventory covers listed Blender ID collections (pointer/name/users; max 256 per kind) and prevents unrecognized added/removed IDs, including orphan objects/meshes/materials in the supported families. This is an in-process modeled-state and bounded inventory audit, not a complete content audit of unrelated foreign datablocks or every RNA property.

Only the current explicitly approved and claimed operation may be compensated. A pure fail-closed decision requires matching exact pre-state and prior inventory (no write evidenced), or exact predicted target-state and expected target inventory (eligible inverse). A partial/unverified change, unknown inventory, closed/expired claim, deadline violation or failed inverse results in terminal outcome_unknown and process-wide private host lock. No automatic recovery/rearm after unknown. Previously applied steps remain committed; later steps are skipped even after verified compensation. The same five-second post-return budget covers apply and recovery; no hard interrupt. Ledger records rolled_back only after re-reading the exact previous modeled context, records and inventory.

## Allowed internal inverses

- Creation: only the newly created object and mesh identified by this step's UUID, pointers, exclusive collection and user counts. Unlink only from owned collection, then remove exclusively unreferenced new object/mesh. No general or remote deletion.
- Transform: restore previous absolute channels and object revision on the same owned object; verify world vertices against the restored state.
- Material: remove only this step's new data-linked material slot and exclusively unreferenced generated material; preserve existing modifier.
- Modifier: remove only this step's exact new modifier pointer; preserve existing material.
- No-write exception: record verified unchanged state, no inverse.

Inverse implementation is deliberately limited to exact complete targets. It does not attempt cleanup of partially created geometry or orphan data from uncertain mutations. A failed or interrupted rollback is unknown even if some writes were restored. No global undo or arbitrary operator.

## Response and recovery scope

Successful commit settlement is outside compensation handling. If an already committed operation's local success receipt is discarded, its one-shot replay returns applied without mutation; no inverse is attempted. The fixture simulates a lost local method return, not actual TCP/MCP loss. No persistent journal, process restart reconciliation, stop/save/load/undo integration or live approval GUI yet; K06f2 must address those separately. Do not mark overall K06f complete until recovery/lifecycle gates are verified.

## Acceptance

Six pure decision tests and two factory-startup Blender fixture modes: verified no-write, primitive, transform, modifier, material restoration; earlier steps preserved; discarded receipt/replay; pre-claim inventory drift; unknown untracked orphan post-write; separate interrupted inverse mode; cross-host lock; baseline cleanup only in test harness. Required markers K06F_BLENDER_COMPENSATION_OK, K06F_BLENDER_RECEIPT_REPLAY_OK, K06F_BLENDER_UNKNOWN_LOCK_OK (both modes) and K06F_BLENDER_CLEANUP_OK (both modes) on both Blender versions. Source and dual-version CI pending. No main merge.


## Initial candidate finding

Pinned bf947e9: 222 source tests passed three platforms (run 50387423690), both real Blender jobs 155456118803 and 155456119175 in run 50387423742 failed material compensation readback at _decoration after removing the single material; new host locked outcome_unknown. A residual object material slot survived the pop path. Correction uses clear of only the verified single newly assigned slot, refresh, and explicitly requires both mesh and object material slot arrays empty before removing the generated unreferenced material. The ownership guard is unchanged. Fresh dual-version CI required; initial failure is not a PASS.


## K06f1 final offline acceptance — PASS

Corrected source 6e984e71a906bea8eeab52e24d695ba9dcab4ed2. PR source run 50387871344 all three platforms SUCCESS; raw logs Windows 155457645767, Ubuntu 155457645605, macOS 155457645241 each report 222/222 OK. K00 run 50387862479 SUCCESS. Full dual Windows Blender host run 50387862421 both jobs SUCCESS (4.5.0 155457612538; 5.3.1 155457613079), including all earlier host regressions. Both raw logs include K06F_BLENDER_COMPENSATION_OK, K06F_BLENDER_RECEIPT_REPLAY_OK and K06F_BLENDER_UNKNOWN_LOCK_OK and K06F_BLENDER_CLEANUP_OK in both normal and inverse_failure modes. Both compensation result arrays exactly equal. Initial failed material-slot attempt retained above; no weakening of modeled state or ownership guards.

| Scenario | Actual compensation | Restored collection revision | Batch outcome |
|---|---|---:|---|
| Exception before creation write | No, verified unchanged | 0 | stopped |
| Completed creation then failure | Remove exact new owned object/mesh | 0 | stopped |
| Completed translation then failure | Restore prior transform | 1 | partial |
| Completed bevel then failure | Remove exact new modifier, preserve material | 2 | partial |
| Completed material then failure | Remove generated material/slot, preserve modifier | 2 | partial |

Local discarded success receipt replay returned applied without duplicate write. Pre-claim unexpected ID inventory blocked write. Post-write extra orphan ID and interrupted inverse each locked outcome_unknown, skipped next step and denied new host; evidence left for trusted reconciliation, cleanup done only by fixture. No actual transport-loss, persistence, crash restart or save/load/undo/GUI lifecycle recovery is claimed. The five-second budget remains post-return only. No arbitrary deletion interface. K06f2 must address real transport/lifecycle/restart and persistence gates; K06g package/local approval remain separate. No user-computer launch and no main merge.
