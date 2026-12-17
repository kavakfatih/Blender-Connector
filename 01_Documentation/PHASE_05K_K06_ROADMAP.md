# FAZ 05K.06 — typed advanced modeling roadmap (proposed, gated)

K06 is design only until K05 closes and the appropriate user permissions are granted. Windows Blender 5.3.1 primary; 4.5.0 compatibility; OpenGL for dedicated GUI. Keep 05J read-only default and verified K04 R2 unchanged. Distinct candidate entrypoint/protocol/package for any write expansion.

| Stage | Scope | Acceptance |
|---|---|---|
| K06a | Typed operation registry and bounded schemas; no new live operations | Exact allowlist, canonical hash and approval per operation; version isolation; reject unknown fields, NaN/Inf/bool, oversized payload, stale revision/ID and remote approval. |
| K06b | Primitive box, cone, sphere, cylinder variants | Explicit mm and bounded segments; actual dimensions and topology on both Blender versions; original data preserved, replay count and failure rollback. |
| K06c | Owned-object translation/rotation and bounded scale | Explicit units/axes, transform matrix and measured world dimensions; existing non-pilot objects rejected; revision mismatch, replay, local preview and approval. |
| K06d | Owned collection organization and bounded multi-operation plans | Object ownership, predictable names, hard resource cap; atomicity or explicit unknown state; each mutation locally approved; no arbitrary existing-scene access. |
| K06e | Material assignment and typed modifiers (non-destructive first) | Finite bounded parameters, owned data only, no external textures/nodes/scripts; verify visible and measured result; destructive modifiers separately gated. |
| K06f | Controlled undo/recovery and dependency checks | No global undo via remote tool; owned operation journal and explicit compensating operation; response loss, partial failure, lease expiry, stop, save/load/switch and restart tests. |
| K06g | Distinct Windows candidate/package and live synthetic acceptance | Dual-version CI, source/frozen/GUI negative and positive tests; verified hashes, exact catalog, local approval, replay, stop, rollback. |

No general Python, shell, arbitrary bpy operators, file access, network, render, save, deletion or production data. Multi-operation semantics, geometry limits and tolerances must be specified and verified before implementation. Mesh dimensions do not constitute analytic CAD or manufacturing certification. Any uncertainty locks new writes pending local reconciliation. ONAY 01–03 remain separate. No main merge without permission.
