"""K06a typed primitive operation registry.

Pure schema/catalog only: no bpy, sockets, MCP registration, or scene mutation.
Not imported by K04/K05 runtime paths. Every future operation needs its own
geometry implementation and positive/negative acceptance before exposure.
"""
from dataclasses import dataclass
import math
import re
from types import MappingProxyType

from .write_gate import fail

SCHEMA_VERSION = 1
NAME_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,40}$")


@dataclass(frozen=True)
class NumericField:
    name: str
    minimum: float
    maximum: float


@dataclass(frozen=True)
class OperationSpec:
    name: str
    category: str
    fields: tuple
    max_vertices: int
    max_faces: int
    fixed_parameters: tuple


def _field(name, minimum=1.0, maximum=1000.0):
    return NumericField(name, minimum, maximum)


# Topology controls are deliberately fixed by the implementation, not caller input.
_SPECS = {
    "create_box": OperationSpec(
        "create_box", "primitive", (_field("width_mm"), _field("depth_mm"),
                                    _field("height_mm")),
        8, 6, ()),
    "create_cylinder": OperationSpec(
        "create_cylinder", "primitive", (_field("diameter_mm"), _field("height_mm")),
        128, 66, (("segments", 64),)),
    "create_cone": OperationSpec(
        "create_cone", "primitive", (_field("base_diameter_mm"),
                                     _field("top_diameter_mm", 0.0, 1000.0),
                                     _field("height_mm")),
        128, 66, (("segments", 64),)),
    "create_uv_sphere": OperationSpec(
        "create_uv_sphere", "primitive", (_field("diameter_mm"),),
        482, 512, (("segments", 32), ("rings", 16))),
}
REGISTRY = MappingProxyType(_SPECS)
del _SPECS  # Drop the mutable backing reference; only the proxy remains.


def operation_names():
    """Stable, sorted operation names; catalog visibility is not permission."""
    return tuple(sorted(REGISTRY))


def get_spec(operation):
    if type(operation) is not str or operation not in REGISTRY:
        fail("unknown_operation")
    return REGISTRY[operation]


def describe_operations():
    """Return detached metadata; callers cannot mutate the registry."""
    return tuple({
        "name": spec.name,
        "category": spec.category,
        "schema_version": SCHEMA_VERSION,
        "fields": tuple({
            "name": field.name,
            "minimum": field.minimum,
            "maximum": field.maximum,
        } for field in spec.fields),
        "topology_budget": {
            "max_vertices": spec.max_vertices,
            "max_faces": spec.max_faces,
        },
        "fixed_parameters": dict(spec.fixed_parameters),
    } for spec in (REGISTRY[name] for name in operation_names()))


def validate_payload(operation, args):
    """Validate exact keys and finite mm values; return a fresh canonical payload."""
    spec = get_spec(operation)
    if (type(args) is not dict or any(type(key) is not str for key in args)):
        fail("invalid_input")
    expected = {"name", *(field.name for field in spec.fields)}
    if set(args) != expected:
        fail("invalid_input")

    name = args["name"]
    if type(name) is not str or NAME_PATTERN.fullmatch(name) is None:
        fail("invalid_input")

    normalized = {
        "schema_version": SCHEMA_VERSION,
        "operation": spec.name,
        "name": name,
    }
    for field in spec.fields:
        value = args[field.name]
        # bool is an int subclass; accept only exact int/float and bound before cast.
        if type(value) not in (int, float):
            fail("invalid_input")
        if value < field.minimum or value > field.maximum:
            fail("invalid_input")
        try:
            number = float(value)
        except (OverflowError, ValueError):
            fail("invalid_input")
        if not math.isfinite(number):
            fail("invalid_input")
        normalized[field.name] = 0.0 if number == 0.0 else number
    return normalized
