# K06c — Typed transform planner and ownership contract

Status: ACCEPTED (offline planner and box transform parity). Date: 18 December 2026 (TR).
Target: Blender 5.3.1 primary; Blender 4.5.0 compatibility required.

## Scope and security boundary

K06c introduces an offline transform planner only. It does not mutate Blender, approve, register MCP tools, connect a tunnel, save files or alter the K04 runtime. The planner accepts a trusted-host snapshot of one connector-owned mesh object and emits a deterministic target plan. A future local host must inspect live Blender datablocks to construct that snapshot; remote callers must never supply it.

## Operations

| Operation | Semantics | Units / limits |
|---|---|---|
| set_translation | Absolute world position; object origin | x/y/z mm, ±10000 |
| set_rotation | Absolute XYZ Euler orientation; Blender XYZ order | x/y/z degrees, ±360 |
| set_scale | Absolute positive local-axis scale factors | 0.1–10.0 |

All operations require request UUID, object UUID and exact expected revision. The object identity and mesh signature are bound into a SHA-256 plan fingerprint. The target revision is exactly current revision + 1. Stale revisions and wrong object IDs fail closed.

## Ownership snapshot requirements

The trusted local host must verify object and owned-collection tags, revision tag, exactly one collection and scene user, one object user, one mesh user, mesh object type, local centered origin, Object mode, and no library link, parent, modifier, constraint, animation, shape keys or materials. Local mesh dimensions must be finite and bounded. The mesh signature must remain unchanged across the transform.

## Geometry checks

The planner computes the world-axis-aligned bounding-box extents from local dimensions, positive scale and Blender XYZ Euler rotation (Rz × Ry × Rx). It rejects any target world extent above 1000 mm. Translation does not change extents. Post-apply verification checks object/collection identity, mesh signature, next revision, exact target transform within 0.01 mm position/extent, 0.0001 degree rotation and 0.000001 scale tolerance and independently recomputed world dimensions.

## Acceptance boundary

Source tests and a Blender embedded-Python parity smoke are required on both 4.5.0 and 5.3.1. The smoke uses only a temporary factory-startup object and removes it, checking the original scene is restored. This proves transform mathematics and snapshot contract only; it is not approval, transactional rollback, live MCP or GUI acceptance.

A one-shot approval ledger, response-loss reconciliation, stop/revoke semantics and transactional Blender host remain a separate future gate before any transform tool is exposed. No production scene or existing object may be transformed.

## Initial Blender smoke finding and correction

The first K06c host run failed at post-apply Euler readback on Blender 4.5.0. The planner required 1e-6 degree equality, tighter than Blender's stored object Euler channel precision. This was a test/verification tolerance defect, not a transform or geometry failure. The comparison tolerance is now 1e-4 degrees, still substantially below practical modeling resolution. The smoke also adds a compound XYZ rotation (25, -30, 45 degrees) after translation, 90-degree rotation and scale, to verify Blender's Euler composition order against the planner. The corrected commit must pass fresh source and dual-Blender CI before acceptance.

## K06c final offline acceptance — PASS

Pinned source 2ea3c73. PR run 50173240643 Windows/Ubuntu/macOS jobs all SUCCESS; macOS log 154726581595 confirms 184 tests OK, Windows/Ubuntu push logs also 184 OK. Dual Windows Blender host run 50173229561 both jobs SUCCESS; raw logs 154726542494 and 154726543053 emit K06C_BLENDER_TRANSFORM_OK for both versions. Compound rotation measured world extents 37.016 × 54.1991 × 54.6304 mm on the test box; corrected Euler tolerance passed. The original run failed on both versions, at the rotation comparison; no initial failure is treated as PASS. Local bounding-box extents are exact for the tested box, conservative bounds for non-box meshes under rotation, not exact vertex extents for every primitive. Actual mesh-specific transform verification remains a future host requirement. No runtime MCP exposure.
