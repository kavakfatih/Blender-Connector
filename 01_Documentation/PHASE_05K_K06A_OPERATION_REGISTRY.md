# K06a — Typed modeling operation registry (offline foundation)

Status: implementation candidate; CI pending. Date: 18 December 2026 (TR).
Parent: K05 technical acceptance. Target Blender 5.3.1; preserve 4.5.0 compatibility.

## Purpose

Create a finite, inspectable schema registry before implementing more modeling operations. This module is pure Python and is deliberately not imported by K04/K05 runtime paths. It has no bpy, socket, MCP adapter, UI registration, tunnel, file, render, save, or geometry execution dependency.

## Current registry

| Operation | Required dimensions (mm) | Fixed topology | Maximum vertices / faces |
|---|---|---|---|
| create_box | width, depth, height: 1–1000 | Fixed six-face box | 8 / 6 |
| create_cylinder | diameter, height: 1–1000 | 64 radial segments | 128 / 66 |
| create_cone | base diameter: 1–1000; top diameter: 0–1000; height: 1–1000 | 64 radial segments | 128 / 66 |
| create_uv_sphere | diameter: 1–1000 | 32 segments, 16 rings | 482 / 512 |

All operations require an ASCII identifier [A-Za-z0-9_-]{1,40}. Inputs must have exact keys; unknown fields, missing fields, booleans, strings, NaN/Inf and out-of-range dimensions fail closed. Numeric values are canonicalized to finite floats. Units are explicit millimetres. Caller-supplied topology parameters are not accepted.

These are schema contracts and conservative complexity budgets, not yet proof of mesh generation or manufacturing-grade geometry. The registry is not a callable modeling tool.

## Security and compatibility invariants

- Registry is an immutable allowlist. No arbitrary Blender operator names, Python, shell, file paths, network, material nodes or external assets.
- No location, rotation, scale, collection or existing-object mutation in K06a.
- No runtime tool discovery or MCP annotation changes; no local or remote approval bypass.
- Existing K04 cylinder implementation, K04 R2 package, K03 package and 05J v0.0.10 package remain unchanged.
- Future geometry must execute on Blender's main thread, in a fresh dedicated synthetic scene and owned collection, with exact operation ID, payload hash, local one-shot approval and revision checks.
- Each primitive needs deterministic topology, vertex/face limits, analytic dimension validation, collision/replay tests, rollback and failure-injection tests on Blender 4.5.0 and 5.3.1 before any tool exposure.
- OpenGL remains the dedicated GUI backend. This offline registry does not launch Blender.

## K06a acceptance

1. Exact four-operation allowlist and immutable metadata.
2. Exact schema key sets and identifier validation.
3. Inclusive numeric bounds; reject bool, non-finite, huge integer, string, null, unknown and malformed values.
4. Canonical integer/float equivalence and detached return values.
5. No Blender, transport, registration or mutation symbols.
6. Run the full source suite, embedded Blender Python smoke on 4.5.0 and 5.3.1, and both-version Blender host workflow; tests not yet run are not accepted as PASS.

## Next stages

- K06b: deterministic mesh generators and measured validation for box, cone, sphere; cylinder parity against the existing K04 implementation.
- K06c: transforms on connector-owned objects only, with explicit axes/units and world-space measurement.
- K06d: collection and bounded multi-operation plan design.
- K06e: materials and typed modifiers on owned data only.
- K06f: recovery and compensating operations; no arbitrary global undo.
- K06g: separate Windows candidate package and live acceptance, only after prior stages pass.

No main merge. K06a is offline only and does not expand the user's live permissions.
