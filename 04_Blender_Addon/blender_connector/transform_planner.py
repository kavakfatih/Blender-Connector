"""K06c offline transform planner and trusted-host ownership contract.

This module plans absolute object transforms only. It never imports bpy,
mutates an object, approves an operation, registers MCP tools or connects to a
transport. A future trusted local host must construct snapshots from live
Blender datablocks and perform its own one-shot approval and transaction.
"""
from dataclasses import dataclass
import hashlib
import json
import math
import re
from types import MappingProxyType

from .write_gate import fail, uuid4_text

SCHEMA_VERSION = 1
MAX_WORLD_EXTENT_MM = 1000.0
MAX_ABS_LOCATION_MM = 10000.0
MAX_REVISION = 2147483647
MESH_HASH_PATTERN = re.compile(r"^[0-9a-f]{64}$")
LOCATION_TOL_MM = 0.01
ROTATION_TOL_DEG = 1e-4  # Blender stores object Euler channels at float precision.
SCALE_TOL = 1e-6


@dataclass(frozen=True)
class TransformField:
    name: str
    minimum: float
    maximum: float
    unit: str


@dataclass(frozen=True)
class TransformSpec:
    name: str
    fields: tuple


@dataclass(frozen=True)
class OwnedObjectSnapshot:
    """Trusted local host evidence; never accept this structure from a remote caller."""
    object_id: str
    collection_id: str
    revision: int
    mesh_signature: str
    local_dimensions_mm: tuple
    location_mm: tuple
    rotation_deg: tuple
    scale: tuple
    object_tag_valid: bool
    collection_tag_valid: bool
    revision_tag_valid: bool
    collection_count: int
    collection_users: int
    object_users: int
    mesh_users: int
    is_scene_object: bool
    is_mesh: bool
    is_library_linked: bool
    has_parent: bool
    modifier_count: int
    constraint_count: int
    has_animation: bool
    has_shape_keys: bool
    material_count: int
    in_object_mode: bool
    origin_centered: bool


@dataclass(frozen=True)
class TransformPlan:
    operation: str
    request_id: str
    object_id: str
    collection_id: str
    expected_revision: int
    next_revision: int
    mesh_signature: str
    local_dimensions_mm: tuple
    target_location_mm: tuple
    target_rotation_deg: tuple
    target_scale: tuple
    world_dimensions_mm: tuple
    plan_hash: str


def _field(name, minimum, maximum, unit):
    return TransformField(name, minimum, maximum, unit)


_SPECS = {
    "set_translation": TransformSpec(
        "set_translation", (
            _field("x_mm", -MAX_ABS_LOCATION_MM, MAX_ABS_LOCATION_MM, "mm"),
            _field("y_mm", -MAX_ABS_LOCATION_MM, MAX_ABS_LOCATION_MM, "mm"),
            _field("z_mm", -MAX_ABS_LOCATION_MM, MAX_ABS_LOCATION_MM, "mm"),
        )),
    "set_rotation": TransformSpec(
        "set_rotation", (
            _field("x_deg", -360.0, 360.0, "degree"),
            _field("y_deg", -360.0, 360.0, "degree"),
            _field("z_deg", -360.0, 360.0, "degree"),
        )),
    "set_scale": TransformSpec(
        "set_scale", (
            _field("scale_x", 0.1, 10.0, "factor"),
            _field("scale_y", 0.1, 10.0, "factor"),
            _field("scale_z", 0.1, 10.0, "factor"),
        )),
}
TRANSFORM_REGISTRY = MappingProxyType(_SPECS)
del _SPECS


def transform_names():
    return tuple(sorted(TRANSFORM_REGISTRY))


def describe_transform_operations():
    return tuple({
        "name": spec.name,
        "schema_version": SCHEMA_VERSION,
        "fields": tuple({
            "name": field.name,
            "minimum": field.minimum,
            "maximum": field.maximum,
            "unit": field.unit,
        } for field in spec.fields),
    } for spec in (TRANSFORM_REGISTRY[name] for name in transform_names()))


def validate_transform_payload(operation, args):
    if type(operation) is not str or operation not in TRANSFORM_REGISTRY:
        fail("unknown_operation")
    spec = TRANSFORM_REGISTRY[operation]
    if type(args) is not dict or any(type(key) is not str for key in args):
        fail("invalid_input")
    expected = {"request_id", "object_id", "expected_revision",
                *(field.name for field in spec.fields)}
    if set(args) != expected:
        fail("invalid_input")
    if not uuid4_text(args["request_id"]) or not uuid4_text(args["object_id"]):
        fail("invalid_input")
    revision = args["expected_revision"]
    if type(revision) is not int or not 1 <= revision < MAX_REVISION:
        fail("invalid_input")

    normalized = {
        "schema_version": SCHEMA_VERSION,
        "operation": operation,
        "request_id": args["request_id"],
        "object_id": args["object_id"],
        "expected_revision": revision,
    }
    for field in spec.fields:
        value = args[field.name]
        if type(value) not in (int, float) or value < field.minimum or value > field.maximum:
            fail("invalid_input")
        try:
            number = float(value)
        except (OverflowError, ValueError):
            fail("invalid_input")
        if not math.isfinite(number):
            fail("invalid_input")
        normalized[field.name] = 0.0 if number == 0.0 else number
    return normalized


def rotation_matrix_xyz(rotation_deg):
    """Blender XYZ Euler convention: Rz @ Ry @ Rx; angles are degrees."""
    rx, ry, rz = (math.radians(value) for value in rotation_deg)
    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)
    return (
        (cy * cz, sx * sy * cz - cx * sz, cx * sy * cz + sx * sz),
        (cy * sz, sx * sy * sz + cx * cz, cx * sy * sz - sx * cz),
        (-sy, sx * cy, cx * cy),
    )


def world_dimensions_mm(local_dimensions_mm, rotation_deg, scale):
    """Axis-aligned world extents of a centered local bounding box."""
    matrix = rotation_matrix_xyz(rotation_deg)
    scaled = tuple(local_dimensions_mm[i] * scale[i] for i in range(3))
    return tuple(round(
        sum(abs(matrix[row][column]) * scaled[column] for column in range(3)), 4
    ) for row in range(3))


def _validate_snapshot(snapshot):
    if type(snapshot) is not OwnedObjectSnapshot:
        fail("invalid_snapshot")
    if (not uuid4_text(snapshot.object_id)
            or not uuid4_text(snapshot.collection_id)
            or type(snapshot.revision) is not int
            or not 1 <= snapshot.revision <= MAX_REVISION
            or type(snapshot.mesh_signature) is not str
            or MESH_HASH_PATTERN.fullmatch(snapshot.mesh_signature) is None):
        fail("invalid_snapshot")

    flags = (
        snapshot.object_tag_valid, snapshot.collection_tag_valid,
        snapshot.revision_tag_valid, snapshot.is_scene_object, snapshot.is_mesh,
        snapshot.in_object_mode, snapshot.origin_centered,
    )
    false_flags = (
        snapshot.is_library_linked, snapshot.has_parent, snapshot.has_animation,
        snapshot.has_shape_keys,
    )
    if (any(type(value) is not bool for value in flags + false_flags)
            or not all(flags) or any(false_flags)):
        fail("ownership_violation")

    counts = (
        snapshot.collection_count, snapshot.collection_users, snapshot.object_users,
        snapshot.mesh_users, snapshot.modifier_count, snapshot.constraint_count,
        snapshot.material_count,
    )
    if any(type(value) is not int or value < 0 for value in counts):
        fail("invalid_snapshot")
    if (snapshot.collection_count != 1 or snapshot.collection_users != 1
            or snapshot.object_users != 1 or snapshot.mesh_users != 1
            or snapshot.modifier_count != 0 or snapshot.constraint_count != 0
            or snapshot.material_count != 0):
        fail("ownership_violation")

    for values, label in (
        (snapshot.local_dimensions_mm, "dimensions"),
        (snapshot.location_mm, "location"),
        (snapshot.rotation_deg, "rotation"),
        (snapshot.scale, "scale"),
    ):
        if (type(values) is not tuple or len(values) != 3
                or any(type(value) not in (int, float) or not math.isfinite(value)
                       for value in values)):
            fail("invalid_snapshot")

    if any(value <= 0 or value > MAX_WORLD_EXTENT_MM
           for value in snapshot.local_dimensions_mm):
        fail("invalid_snapshot")
    if any(abs(value) > MAX_ABS_LOCATION_MM for value in snapshot.location_mm):
        fail("invalid_snapshot")
    if any(abs(value) > 360.0 for value in snapshot.rotation_deg):
        fail("invalid_snapshot")
    if any(value < 0.1 or value > 10.0 for value in snapshot.scale):
        fail("invalid_snapshot")
    current_dimensions = world_dimensions_mm(
        snapshot.local_dimensions_mm, snapshot.rotation_deg, snapshot.scale)
    if any(value > MAX_WORLD_EXTENT_MM + LOCATION_TOL_MM
           for value in current_dimensions):
        fail("transform_out_of_bounds")
    return snapshot


def _plan_hash(operation, request_id, object_id, collection_id,
               expected_revision, next_revision, mesh_signature,
               local_dimensions, location, rotation, scale, world_dimensions):
    body = {
        "schema_version": SCHEMA_VERSION,
        "operation": operation,
        "request_id": request_id,
        "object_id": object_id,
        "collection_id": collection_id,
        "expected_revision": expected_revision,
        "next_revision": next_revision,
        "mesh_signature": mesh_signature,
        "local_dimensions_mm": list(local_dimensions),
        "target_location_mm": list(location),
        "target_rotation_deg": list(rotation),
        "target_scale": list(scale),
        "world_dimensions_mm": list(world_dimensions),
    }
    encoded = json.dumps(body, sort_keys=True, separators=(",", ":"),
                         allow_nan=False).encode("ascii")
    return hashlib.sha256(encoded).hexdigest()


def plan_transform(operation, args, snapshot):
    """Create a deterministic target plan; does not mutate or approve Blender."""
    payload = validate_transform_payload(operation, args)
    state = _validate_snapshot(snapshot)
    if payload["object_id"] != state.object_id:
        fail("wrong_object")
    if payload["expected_revision"] != state.revision:
        fail("stale_revision")

    location = tuple(float(value) for value in state.location_mm)
    rotation = tuple(float(value) for value in state.rotation_deg)
    scale = tuple(float(value) for value in state.scale)

    if operation == "set_translation":
        location = tuple(payload[key] for key in ("x_mm", "y_mm", "z_mm"))
    elif operation == "set_rotation":
        rotation = tuple(payload[key] for key in ("x_deg", "y_deg", "z_deg"))
    elif operation == "set_scale":
        scale = tuple(payload[key] for key in ("scale_x", "scale_y", "scale_z"))

    dimensions = world_dimensions_mm(state.local_dimensions_mm, rotation, scale)
    if any(value <= 0.0 or value > MAX_WORLD_EXTENT_MM + LOCATION_TOL_MM
           for value in dimensions):
        fail("transform_out_of_bounds")

    next_revision = state.revision + 1
    fingerprint = _plan_hash(
        operation, payload["request_id"], state.object_id, state.collection_id,
        state.revision, next_revision, state.mesh_signature,
        tuple(float(value) for value in state.local_dimensions_mm),
        location, rotation, scale, dimensions,
    )
    return TransformPlan(
        operation=operation,
        request_id=payload["request_id"],
        object_id=state.object_id,
        collection_id=state.collection_id,
        expected_revision=state.revision,
        next_revision=next_revision,
        mesh_signature=state.mesh_signature,
        local_dimensions_mm=tuple(float(value) for value in state.local_dimensions_mm),
        target_location_mm=location,
        target_rotation_deg=rotation,
        target_scale=scale,
        world_dimensions_mm=dimensions,
        plan_hash=fingerprint,
    )


def verify_applied_snapshot(plan, snapshot):
    """Verify a trusted post-apply snapshot; never performs the apply itself."""
    if type(plan) is not TransformPlan:
        fail("commit_mismatch")
    expected_hash = _plan_hash(
        plan.operation, plan.request_id, plan.object_id, plan.collection_id,
        plan.expected_revision, plan.next_revision, plan.mesh_signature,
        plan.local_dimensions_mm, plan.target_location_mm,
        plan.target_rotation_deg, plan.target_scale, plan.world_dimensions_mm,
    )
    if (plan.plan_hash != expected_hash
            or plan.next_revision != plan.expected_revision + 1):
        fail("commit_mismatch")
    state = _validate_snapshot(snapshot)
    if (state.object_id != plan.object_id
            or state.collection_id != plan.collection_id
            or state.revision != plan.next_revision
            or state.mesh_signature != plan.mesh_signature
            or tuple(state.local_dimensions_mm) != plan.local_dimensions_mm):
        fail("commit_mismatch")

    for actual, expected in zip(state.location_mm, plan.target_location_mm):
        if abs(actual - expected) > LOCATION_TOL_MM:
            fail("commit_mismatch")
    for actual, expected in zip(state.rotation_deg, plan.target_rotation_deg):
        if abs(actual - expected) > ROTATION_TOL_DEG:
            fail("commit_mismatch")
    for actual, expected in zip(state.scale, plan.target_scale):
        if abs(actual - expected) > SCALE_TOL:
            fail("commit_mismatch")

    measured = world_dimensions_mm(
        state.local_dimensions_mm, state.rotation_deg, state.scale)
    if any(abs(actual - expected) > LOCATION_TOL_MM
           for actual, expected in zip(measured, plan.world_dimensions_mm)):
        fail("commit_mismatch")
    return True
