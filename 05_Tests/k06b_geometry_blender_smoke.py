"""Build each K06b primitive as a temporary Blender Mesh datablock only.

Factory-startup headless test; no object, scene, file, render, transport or MCP
registration. Each mesh datablock is removed immediately after measurement.
"""
import importlib
import json
from pathlib import Path
import sys
import types

import bpy

assert bpy.app.background and not bpy.data.filepath
assert bpy.app.version >= (4, 5, 0)
root = Path(__file__).resolve().parents[1] / "04_Blender_Addon" / "blender_connector"
package = types.ModuleType("bc_k06b_embedded")
package.__path__ = [str(root)]
sys.modules[package.__name__] = package
geometry = importlib.import_module(package.__name__ + ".primitive_geometry")

payloads = {
    "create_box": {"name": "K06B_Box", "width_mm": 20, "depth_mm": 30, "height_mm": 40},
    "create_cylinder": {"name": "K06B_Cylinder", "diameter_mm": 100, "height_mm": 20},
    "create_cone": {"name": "K06B_Cone", "base_diameter_mm": 100,
                    "top_diameter_mm": 0, "height_mm": 50},
    "create_uv_sphere": {"name": "K06B_Sphere", "diameter_mm": 50},
}
baseline = {
    "objects": len(bpy.data.objects),
    "meshes": len(bpy.data.meshes),
    "scenes": len(bpy.data.scenes),
    "scene_objects": tuple(obj.as_pointer() for obj in bpy.context.scene.objects),
    "filepath": bpy.data.filepath,
}
results = []

for operation, payload in payloads.items():
    data = geometry.generate_mesh(operation, payload)
    metrics = geometry.measure_mesh(data)
    mesh = bpy.data.meshes.new(payload["name"] + "_Temporary")
    try:
        mesh.from_pydata(data.vertices, [], data.faces)
        mesh.update(calc_edges=True)
        changed = mesh.validate(verbose=False)
        assert changed is False, (operation, "Blender repaired invalid topology")
        assert len(mesh.vertices) == metrics.vertex_count
        assert len(mesh.edges) == metrics.edge_count
        assert len(mesh.polygons) == metrics.face_count

        coords = [tuple(vertex.co) for vertex in mesh.vertices]
        measured = tuple(round(
            (max(vertex[axis] for vertex in coords)
             - min(vertex[axis] for vertex in coords)) * 1000.0, 4)
            for axis in range(3))
        assert all(abs(a - b) <= geometry.TOL_MM
                   for a, b in zip(measured, metrics.dimensions_mm)), (
                       operation, measured, metrics.dimensions_mm)

        for polygon in mesh.polygons:
            center = tuple(
                sum(coords[index][axis] for index in polygon.vertices)
                / len(polygon.vertices) for axis in range(3))
            normal = tuple(polygon.normal)
            assert sum(normal[i] * center[i] for i in range(3)) > 0.0, (
                operation, "inward face normal")

        results.append({
            "operation": operation,
            "vertices": len(mesh.vertices),
            "edges": len(mesh.edges),
            "faces": len(mesh.polygons),
            "dimensions_mm": measured,
            "signed_volume_mm3": metrics.signed_volume_mm3,
        })
    finally:
        bpy.data.meshes.remove(mesh)

assert len(bpy.data.objects) == baseline["objects"]
assert len(bpy.data.meshes) == baseline["meshes"]
assert len(bpy.data.scenes) == baseline["scenes"]
assert tuple(obj.as_pointer() for obj in bpy.context.scene.objects) == baseline["scene_objects"]
assert bpy.data.filepath == baseline["filepath"]

print("K06B_BLENDER_MESH_OK", bpy.app.version_string,
      json.dumps(results, sort_keys=True))
