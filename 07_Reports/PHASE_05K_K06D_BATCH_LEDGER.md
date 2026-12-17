# K06d — Offline bounded multi-operation ledger

Status: implementation candidate; source CI pending. 18 December 2026 (TR).

The ledger coordinates one batch per local session, with at most eight sequential steps, eight total owned objects, 2048 total vertices and 2048 total faces. These are deliberately conservative pilot limits, not production limits. It accepts only the K06a primitive and K06c transform schemas. Transform object revision is distinct from the scene/collection revision. No automatic creation-to-transform reference resolution is implemented; a future host must bind actual object UUIDs.

The trusted host must independently establish the isolated owned collection, scene identity, exact revision and canonical full-state hash, construct a concrete operation preview and predicted post-state, and verify the actual post-state. The ledger checks those supplied contracts, not Blender itself. It must never accept Context objects, preview hashes or settlement evidence from a remote caller. No arbitrary Python, file, socket, MCP entrypoint, bpy or callback.

Each step is prepared and explicitly approved by the local UI against a hash binding batch, step, normalized payload, pre-state, target-state and concrete preview. Approval is one-shot; a claim returns a detached payload once. Subsequent steps cannot start until the previous step is settled. Session lifetime 900 s, preparation/approval/claim windows at most 60 s; future execution host must additionally enforce a shorter cooperative mutation deadline. Main-thread guard; clock rollback fails closed.

Completed steps remain applied. Confirmed current-step rollback stops the batch, preserving earlier commits (partial). Unverified rollback, mismatched post-state, context change after claim, expiration after claim or revocation after claim result in terminal outcome_unknown; all later steps skipped. Status is local-only and detached, available after closure for reconciliation. No retry, rearm, automatic rollback or crash-persistent ledger.

## Acceptance boundary

Pure source unit tests cover sequential claims, replay after completion or in-flight, per-step approval, order, input detachment, expiry/revocation, context and settlement mismatches, verified/unverified rollback, caps, thread and clock guards. CI must run before acceptance. These are simulations of a trusted host contract, not actual Blender transactions. Next gate: implement trusted snapshot construction, actual isolated collection/geometry transaction executor, real Blender fault injection and rollback verification before MCP exposure. K04/05J verified packages and runtime unchanged. No main merge.
