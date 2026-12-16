"""Read-only scene summary. Call build_snapshot only on Blender's main thread."""
from itertools import islice

MAX_ITEMS = 200

def _names(items):
    return [str(item.name)[:256] for item in islice(items, MAX_ITEMS)]

def build_snapshot(bpy):
    scene = bpy.context.scene
    objects = []
    for obj in islice(scene.objects, MAX_ITEMS):
        objects.append({
            "name": str(obj.name)[:256],
            "type": str(obj.type),
            "dimensions_bu": [float(v) for v in obj.dimensions],
            "parent": str(obj.parent.name)[:256] if obj.parent else None,
            "materials": _names(slot.material for slot in obj.material_slots if slot.material),
        })
    return {
        "blender_version": str(bpy.app.version_string),
        "scene": str(scene.name)[:256],
        "frame": int(scene.frame_current),
        "units": {"system": str(scene.unit_settings.system),
                  "scale_length": float(scene.unit_settings.scale_length)},
        "object_count": len(scene.objects),
        "objects_truncated": len(scene.objects) > MAX_ITEMS,
        "objects": objects,
        "collections": _names(scene.collection.children),
        "materials_scope": "object material slots",
        "camera": str(scene.camera.name)[:256] if scene.camera else None,
    }
