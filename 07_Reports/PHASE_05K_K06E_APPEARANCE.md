# K06e1 — Typed material and modifier planning / Blender parity candidate

18 December 2026 (TR). Windows Blender 5.3.1 primary, 4.5.0 compatibility required. No runtime registration or live MCP exposure.

## Chosen pilot allowlist

| Operation | Required explicit parameters | Fixed safe behavior |
|---|---|---|
| assign_material | Linear RGB channels 0–1; metallic 0–1; roughness 0–1 | Alpha 1, default Principled BSDF connected to Material Output; generated unique material name, no texture, arbitrary node or shader |
| add_bevel | Width 0.1–5 mm; integer segments 1–4 | Pristine unscaled K06b box only; width at most one-quarter of smallest local dimension; positive edge offset, profile .5, angle limit 30 degrees, clamp overlap |
| add_triangulate | No user modifier controls | K06b primitive, FIXED quad method, CLIP n-gon method, min vertices 4; predicted face budget sum(n−2) |

Every request has exact operation ID/request UUID, object UUID and expected current object revision. No arbitrary modifier names or property keys. One decoration of a pristine owned object only: a material and a modifier cannot yet be combined on one object. The pilot does not edit/replace existing materials/modifiers, apply modifiers destructively, change transform policy or manipulate external data. Existing K06d host still deliberately rejects decorated objects.

## Pure planning

appearance_planner.py validates exact schemas, finite bounded fields, ownership constraints through the K06c snapshot, fresh identity and revision, and actual K06b float32 mesh signature against trusted creation evidence. The source creation parameters are not remote operation parameters. Immutable plans bind exact snapshot, canonical input, fixed parameter set, base mesh signature, next revision and geometry caps. Preview hashes are integrity checks, not authorization.

Evaluated-geometry verifier checks closed opposite-directed manifold edge use, finite bounded coordinates, nondegenerate triangles, vertex/face/loop limits, local mesh dimensions within 0.01 mm, positive signed volume; material must leave base mesh unchanged; triangulation must preserve vertices, subdivide each source face and conserve signed volume; bevel on a centered box must add topology, reduce volume and exhibit the specified offset on each principal face while preserving overall extents. Bevel topology uses conservative cap 512 vertices/faces (not exact predicted counts); global per-operation evaluated cap 1024 vertices/2048 faces/8192 loops. This is not a general CAD topology validator or a proof for arbitrary meshes. Exact representable boundary widths can be conservatively rejected due to float32 readback. Shader values are linear Blender inputs, not measured optical properties.

## Blender parity fixture

The real Blender smoke constructs eight pristine objects using the accepted offline K06d creation host and local one-shot creation approval. A trusted test fixture only applies the new operations to locally planned objects: one material, three bevels (1, 2, 4 segments), triangulation of the box, cylinder, sphere and cone. It measures evaluated geometry from Blender depsgraph, verifies fixed material/node/link/parameter readback, original mesh and transform identity, exclusive ownership, unchanged factory scene objects, and cleanup. This fixture is not a production executor and does not claim new operation approval, replay or atomic commit through the K06d ledger. Its cleanup is test harness only, not a deletion API. No network, arbitrary Python request, render, external file, save, or remote exposure.

## Acceptance

Source tests and dual Blender host smoke candidate added. Await CI on pinned source. Required markers K06E_BLENDER_APPEARANCE_OK and K06E_BLENDER_CLEANUP_OK on both versions. Next K06e2: extend owned-state digest and bounded aggregate evaluated complexity, explicit per-operation preview approval, claim/settlement and decorated-object eligibility without weakening K06d. K06f recovery and K06g package/live gates remain separate. No main merge.
