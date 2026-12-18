# K06b — Deterministic primitive mesh geometry

Status: ACCEPTED — source and dual-Blender runtime checks PASS. Date: 18 December 2026 (TR). Date: 18 December 2026 (TR).
Primary target: Windows Blender 5.3.1. Blender 4.5.0 compatibility required.

## Scope

K06b adds pure-Python mesh generators for the four K06a schemas. It does not add a Blender operator, MCP route, tool registration, local approval route, tunnel command, package, save, render or scene mutation. The new module is not imported by K04/K05 runtime code. A separate factory-startup Blender smoke creates temporary mesh datablocks only, measures them, and removes them before exit.

## Mesh contracts

| Primitive | Dimensions | Vertices | Edges | Faces |
|---|---|---:|---:|---:|
| Box | Width × depth × height | 8 | 12 | 6 |
| Cylinder | Diameter × diameter × height | 128 | 192 | 66 |
| Cone, top diameter = 0 | Max(base, top) × same × height | 65 | 128 | 65 |
| Frustum, nonzero top diameter | Max(base, top) × same × height | 128 | 192 | 66 |
| UV sphere | Diameter × diameter × diameter | 482 | 992 | 512 |

Cylinder geometry is required to match the accepted K02 64-segment vertex and face ordering exactly. All dimensions are millimetres at the API and metres in mesh coordinates. Geometry is centered at the origin with identity transforms implied. Cone apex uses one vertex, not a degenerate coincident ring. UV sphere uses 32 segments and 16 latitude divisions, with shared pole vertices.

## Validation

The source validator checks finite coordinates, unique vertices/faces, valid indices, all vertices used, nondegenerate faces, paired directed manifold edges, outward face winding, positive signed volume, Euler characteristic 2, topology budgets and measured axis extents within 0.01 mm. It is not a self-intersection proof or analytic B-rep.

The Blender smoke passes the same data through Blender Mesh.from_pydata, verifies Blender does not repair it, checks actual vertex/edge/polygon counts, measured dimensions and outward polygon normals, then removes each temporary mesh. Original scene/object counts and file path must remain unchanged.

## Acceptance gate

- Pure source tests: topology, dimensions, deterministic output, invalid inputs, tamper rejection, outward winding and cylinder parity.
- Embedded Blender Python smoke on 4.5.0 and 5.3.1.
- Existing K00/K01/K02/K04 regressions must remain green.
- No new live MCP tool or package until K06c+ ownership, approval, rollback and failure semantics are implemented and separately accepted.
- A green source test alone is not Blender-runtime acceptance; a green headless mesh smoke is not GUI/live ChatGPT acceptance.

No main merge, package replacement, user-machine operation or production-scene mutation.

## K06b acceptance evidence — PASS

Pinned implementation commit: 03f56a40887f255d95034952bdedacdf44ffe19e.

- General source CI [run 50171922998](https://github.com/kavakfatih/Blender-Connector/actions/runs/50171922998): Windows, Ubuntu and macOS all completed successfully; each platform log reports 172/172 source tests, including all 10 K06b tests.
- Windows dual-Blender host CI [run 50171923057](https://github.com/kavakfatih/Blender-Connector/actions/runs/50171923057): jobs 154721927346 (Blender 4.5.0) and 154721927860 (Blender 5.3.1) both completed SUCCESS. Both logs contain K06B_BLENDER_MESH_OK and K06A_REGISTRY_BLENDER_OK. The full host jobs, including the pre-existing K00/K01/K02/K03/K04 regressions, completed successfully.
- K00 frozen probe workflow [run 50171922985](https://github.com/kavakfatih/Blender-Connector/actions/runs/50171922985) completed SUCCESS.

| Primitive | Blender versions | Measured mm | Vertices / edges / faces | Signed volume mm³ |
|---|---|---|---|---:|
| Box | 4.5.0 and 5.3.1 | 20 × 30 × 40 | 8 / 12 / 6 | 24000.000000 |
| Cylinder | 4.5.0 and 5.3.1 | 100 × 100 × 20 | 128 / 192 / 66 | 156827.424527 |
| Cone (single apex) | 4.5.0 and 5.3.1 | 100 × 100 × 50 | 65 / 128 / 65 | 130689.520439 |
| UV sphere | 4.5.0 and 5.3.1 | 50 × 50 × 50 | 482 / 992 / 512 | 64405.339700 |

The Blender smoke verified that Mesh.from_pydata required no repair, actual Blender vertex/edge/polygon counts matched the pure generator, actual dimensions were within 0.01 mm, all polygon normals pointed outward, and temporary mesh datablocks were removed with scene/object/file state unchanged. Source tests also prove exact K02 cylinder vertex and face ordering parity.

K06b is accepted as an offline geometry foundation. These are bounded faceted polygon meshes, not analytic CAD B-rep. No transform, production-scene, MCP, GUI, normal ChatGPT, Secure MCP Tunnel or live write acceptance is claimed. No package was built or replaced and no main merge occurred.
