# FAZ 05K / K06 — Advanced modeling roadmap

Date: 18 December 2026 (TR). Windows Blender 5.3.1 is primary; Blender 4.5.0 compatibility is mandatory. Dedicated GUI uses OpenGL. No Adam, Codex or Work. No main merge without explicit user approval.

## K05 technical acceptance decision

K05 is technically accepted on the evidence below. A fresh BC-TEST-015 live tunnel round-trip is intentionally not required: it would repeat the already completed BC-TEST-010 v0.0.10 live acceptance without changing the 05J code or package. The prior 05J report records J01–J08 PASS, including the exact three-tool read-only catalog, scene/status reads, stop/revoke, tunnel shutdown and environment cleanup. The original v0.0.10 artifact was downloaded and independently checked in this session: outer SHA-256 matches GitHub's artifact digest and inner ZIP SHA-256 matches its included checksum. K05 CI additionally confirms the legacy catalog is immutable against stale K04 write-tool environment flags, rejects v4 pairing and denies cached write calls.

K04 shutdown was rechecked locally: all 11 requested environment names absent; tunnel-client and BlenderConnectorK04Candidate processes absent; loopback /readyz unreachable; current clipboard data object empty; dedicated K04 Blender window closed without saving. Windows clipboard history/sync setting was not independently confirmed and remains a hygiene note before any future credential-bearing live pilot. No secrets were copied into ChatGPT. No main merge.

## K06 stages

| Stage | Scope | Gate |
|---|---|---|
| K06a | Typed immutable operation registry and bounded schemas; offline only | Exact allowlist, finite mm inputs, complexity budgets, negative tests, no runtime registration |
| K06b | Deterministic box, cone, sphere generators; cylinder parity | Analytic dimension/topology validation on 4.5.0 and 5.3.1, negative geometry, rollback |
| K06c | Typed offline transform planner for connector-owned objects: absolute world position, XYZ Euler rotation, positive bounded local scale | Ownership snapshot contract, mm/degree units, world-AABB validation, object ID/revision checks, deterministic plan hashes and Blender math parity |
| K06d | Owned collections and bounded multi-operation plans | One-shot approval per operation, explicit partial/unknown state, resource cap |
| K06e | Materials and typed modifiers | Owned data only, bounded parameters, no external textures or arbitrary nodes/scripts |
| K06f | Recovery and compensating operations | No remote global undo; failure, response-loss, stop, save/load and restart tests |
| K06g | Separate Windows candidate package and live acceptance | Dual Blender CI, source/frozen/GUI tests, hashes, explicit local authorization |

K06a implementation details: see PHASE_05K_K06A_OPERATION_REGISTRY.md.

## Non-goals and hard boundaries

No general Python, shell, arbitrary bpy operator, arbitrary file access, network access, external assets, render, save, delete, or production-scene mutation. Every new operation remains offline until its schema, ownership model, geometric validation, failure semantics and CI pass. K04 R2 and all previous verified artifacts remain immutable. No K06 code is exposed through the live MCP adapter in K06a.
\n\n## K06a source and embedded-runtime evidence\n\nHead K06a commit c25df28: PR general Windows and Ubuntu each passed 162/162 source tests; Windows host CI passed actual embedded registry smoke in Blender 4.5.0 and 5.3.1 (`K06A_REGISTRY_BLENDER_OK`), with both host jobs successful. The macOS PR job remained queued at the last status check; no macOS-specific runtime claim. K06a schema registry remains offline and unregistered.\n\n## K06b implementation candidate\n\nK06b pure mesh generator and Blender Mesh datablock smoke are added in this commit. Acceptance is pending fresh CI on both Blender versions and all general test platforms. See PHASE_05K_K06B_GEOMETRY.md.\n
## K06b final acceptance — PASS

Pinned commit 03f56a4. General source run 50171922998 passed Windows, Ubuntu and macOS with 172/172 tests on each platform. Dual-Blender host run 50171923057 passed both Windows jobs for Blender 4.5.0 and 5.3.1; logs contain K06B_BLENDER_MESH_OK for all four primitives, with exact topology and dimensions recorded in PHASE_05K_K06B_GEOMETRY.md. The full host workflow also passed the existing K00–K04 regressions. K06b remains offline and is not exposed through MCP.

## K06c implementation boundary

K06c will first implement a pure typed transform planner and a trusted-host ownership snapshot contract. Translation is absolute world position in mm; rotation is absolute XYZ Euler degrees; scale is absolute positive local-axis factors. The planner will reject stale revisions, wrong object IDs, non-connector-owned or shared/linked/parented/modified/animated objects, and world AABBs over 1000 mm. It will not itself mutate Blender or register tools. Actual transactional host integration, approval, replay ledger and rollback remain a later gated stage.
\n\n## K06c implementation candidate\n\nAdded transform_planner.py, source tests and a temporary-object Blender parity smoke. It is offline planning only; no runtime mutation or MCP exposure. Acceptance is pending the fresh source and dual-Blender CI runs. See PHASE_05K_K06C_TRANSFORMS.md.\n
## K06c final offline acceptance — PASS

Pinned source 2ea3c73. PR run 50173240643 Windows/Ubuntu/macOS jobs all SUCCESS; macOS log 154726581595 confirms 184 tests OK, Windows/Ubuntu push logs also 184 OK. Dual Windows Blender host run 50173229561 both jobs SUCCESS; raw logs 154726542494 and 154726543053 emit K06C_BLENDER_TRANSFORM_OK for both versions. Compound rotation measured world extents 37.016 × 54.1991 × 54.6304 mm on the test box; corrected Euler tolerance passed. The original run failed on both versions, at the rotation comparison; no initial failure is treated as PASS. Local bounding-box extents are exact for the tested box, conservative bounds for non-box meshes under rotation, not exact vertex extents for every primitive. Actual mesh-specific transform verification remains a future host requirement. No runtime MCP exposure.

K06d offline sequential ledger candidate added; tests pending. One-shot local approval per step, bounded collection-state contract, terminal partial/unknown semantics, no actual mutation or MCP exposure. See PHASE_05K_K06D_BATCH_LEDGER.md.


K06d pure ledger source gate PASS at 877858f (198 source tests; all prior host regressions green). New private real-Blender isolated batch host candidate now derives owned geometry and context, binds creation UUIDs and verifies actual transformed vertices; dual-version smoke pending. K06f recovery and K06g live package remain gated. No MCP exposure.

- K06d Windows offline host PASS at ab369a3; run 50381251166 both Blender versions and all prior host regressions success, three K06d markers each. 198 Windows/Ubuntu source tests, fresh macOS source queued. See PHASE_05K_K06D_BATCH_LEDGER.md for measured geometry, failure semantics and limitations. No runtime MCP, no main merge.


K06e1 candidate: offline typed assign_material, add_bevel and add_triangulate planner, pristine K06b mesh proof, evaluated geometry verification and real dual-version Blender fixture. No new operation ledger/executor integration; K06e2 required. See PHASE_05K_K06E_APPEARANCE.md.

- K06e1 offline planner and Blender parity PASS at 47d2b21: 210/210 Windows/Ubuntu/macOS source; dual host 50382760889 all prior regressions and eight appearance metrics identical in 4.5.0/5.3.1. K06d macOS 198/198 confirmed after queue. K06e2 approval/ledger/executor integration pending, no MCP, no main merge.


K06e2 private mixed batch host candidate: creation, pristine transform, material and modifier one-shot approval, aggregate evaluated bounds, owned readback and fault lock. See PHASE_05K_K06E2_BATCH.md; CI pending. K06f recovery and K06g live gate remain separate.

- K06e2 offline integration PASS at d229d06; 216/216 Windows/Ubuntu/macOS, full Windows Blender 4.5.0/5.3.1 host run 50384479733 with identical eight-step metrics and fault/cleanup markers. K06e offline gate accepted. K06f recovery/compensation next; no runtime or local launch, no main merge. See PHASE_05K_K06E2_BATCH.md.


K06f1 candidate: verified current-claim compensation only on exact pre/target evidence plus bounded ID inventory, pure recovery policy, isolated host and two real Blender fixture modes; CI pending. K06f2 actual transport/lifecycle/restart/persistence evidence remains gated. See PHASE_05K_K06F1_RECOVERY.md.

- K06f1 offline compensation PASS at 6e984e7 (initial bf947e9 failed material slot readback; exact slot-clear correction passed 222/222 Windows/Ubuntu/macOS and full dual Blender 50387862421 with all recovery markers). K06f2 actual transport/lifecycle/persistent recovery still pending. No MCP/live launch or main merge. See PHASE_05K_K06F1_RECOVERY.md.
