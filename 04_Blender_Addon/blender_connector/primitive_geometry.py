"""K06b deterministic, offline primitive mesh generators.

Pure Python mesh data only. No bpy, scene access, transport, MCP registration,
file access or mutation. Blender integration is exercised by a separate
factory-startup smoke script; this module is not imported by K04/K05 runtime.
"""
from dataclasses import dataclass
import math

from .modeling_registry import REGISTRY, get_spec, validate_payload
from .write_gate import fail

TOL_MM = 0.01
_FACE_AREA2_MIN = 1e-18
_VOLUME_MIN_M3 = 1e-20


@dataclass(frozen=True)
class MeshData:
    operation: str
    vertices: tuple
    faces: tuple
    expected_dimensions_mm: tuple


@dataclass(frozen=True)
class MeshMetrics:
    vertex_count: int
    edge_count: int
    face_count: int
    dimensions_mm: tuple
    signed_volume_mm3: float
    euler_characteristic: int


def _ring(radius_m, z_m, segments):
    return tuple(
        (radius_m * math.cos(2.0 * math.pi * i / segments),
         radius_m * math.sin(2.0 * math.pi * i / segments),
         z_m)
        for i in range(segments)
    )


def _box(payload):
    x = payload["width_mm"] / 2000.0
    y = payload["depth_mm"] / 2000.0
    z = payload["height_mm"] / 2000.0
    vertices = (
        (-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
        (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z),
    )
    # Every face is wound outward.
    faces = (
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5),
        (2, 3, 7, 6), (3, 0, 4, 7),
    )
    return vertices, faces


def _cylinder(payload, segments):
    # Deliberately byte-for-byte equivalent in calculation/order to K02's
    # accepted 64-segment cylinder geometry.
    radius = payload["diameter_mm"] / 2000.0
    half_height = payload["height_mm"] / 2000.0
    vertices = tuple(
        (radius * math.cos(2.0 * math.pi * i / segments),
         radius * math.sin(2.0 * math.pi * i / segments), level)
        for level in (-half_height, half_height)
        for i in range(segments)
    )
    faces = [
        tuple(reversed(range(segments))),
        tuple(range(segments, 2 * segments)),
    ]
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((i, j, j + segments, i + segments))
    return vertices, tuple(faces)


def _cone(payload, segments):
    base_radius = payload["base_diameter_mm"] / 2000.0
    top_radius = payload["top_diameter_mm"] / 2000.0
    half_height = payload["height_mm"] / 2000.0
    bottom = _ring(base_radius, -half_height, segments)
    vertices = list(bottom)
    faces = [tuple(reversed(range(segments)))]

    if top_radius == 0.0:
        # One true apex; never create 64 coincident vertices or degenerate faces.
        apex = len(vertices)
        vertices.append((0.0, 0.0, half_height))
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((i, j, apex))
    else:
        top = _ring(top_radius, half_height, segments)
        vertices.extend(top)
        faces.append(tuple(range(segments, 2 * segments)))
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((i, j, j + segments, i + segments))

    return tuple(vertices), tuple(faces)


def _uv_sphere(payload, segments, rings):
    radius = payload["diameter_mm"] / 2000.0
    vertices = [(0.0, 0.0, radius)]
    for ring in range(1, rings):
        phi = math.pi * ring / rings
        z = radius * math.cos(phi)
        radial = radius * math.sin(phi)
        vertices.extend(
            (radial * math.cos(2.0 * math.pi * i / segments),
             radial * math.sin(2.0 * math.pi * i / segments), z)
            for i in range(segments)
        )

    south = len(vertices)
    vertices.append((0.0, 0.0, -radius))
    faces = []

    # North fan.
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((0, 1 + i, 1 + j))

    # Quads between each pair of latitude rings.
    for ring in range(rings - 2):
        upper = 1 + ring * segments
        lower = upper + segments
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((lower + i, lower + j, upper + j, upper + i))

    # South fan, reversed relative to the north fan.
    last = 1 + (rings - 2) * segments
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((south, last + j, last + i))

    return tuple(vertices), tuple(faces)


def _expected_dimensions(operation, payload):
    if operation == "create_box":
        return (payload["width_mm"], payload["depth_mm"], payload["height_mm"])
    if operation == "create_cylinder":
        return (payload["diameter_mm"], payload["diameter_mm"], payload["height_mm"])
    if operation == "create_cone":
        diameter = max(payload["base_diameter_mm"], payload["top_diameter_mm"])
        return (diameter, diameter, payload["height_mm"])
    diameter = payload["diameter_mm"]
    return (diameter, diameter, diameter)


def _measured_dimensions(vertices):
    return tuple(round(
        (max(vertex[axis] for vertex in vertices)
         - min(vertex[axis] for vertex in vertices)) * 1000.0, 4
    ) for axis in range(3))


def _cross(a, b):
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def validate_mesh_data(mesh):
    """Validate closed, consistently outward-wound, bounded primitive topology."""
    if type(mesh) is not MeshData or type(mesh.operation) is not str:
        fail("geometry_invalid")
    if mesh.operation not in REGISTRY:
        fail("geometry_invalid")
    spec = get_spec(mesh.operation)
    if (type(mesh.vertices) is not tuple or type(mesh.faces) is not tuple
            or type(mesh.expected_dimensions_mm) is not tuple
            or len(mesh.expected_dimensions_mm) != 3
            or not mesh.vertices or not mesh.faces
            or len(mesh.vertices) > spec.max_vertices
            or len(mesh.faces) > spec.max_faces):
        fail("geometry_invalid")

    for value in mesh.expected_dimensions_mm:
        if type(value) not in (int, float) or not math.isfinite(value) or value <= 0:
            fail("geometry_invalid")

    for vertex in mesh.vertices:
        if (type(vertex) is not tuple or len(vertex) != 3
                or any(type(value) not in (int, float) or not math.isfinite(value)
                       for value in vertex)):
            fail("geometry_invalid")
    if len(set(mesh.vertices)) != len(mesh.vertices):
        fail("geometry_invalid")

    directed_edges = set()
    undirected_edges = set()
    used_vertices = set()
    face_keys = set()
    signed_volume = 0.0

    for face in mesh.faces:
        if (type(face) is not tuple or len(face) < 3
                or any(type(index) is not int or index < 0
                       or index >= len(mesh.vertices) for index in face)
                or len(set(face)) != len(face)):
            fail("geometry_invalid")
        face_key = tuple(sorted(face))
        if face_key in face_keys:
            fail("geometry_invalid")
        face_keys.add(face_key)
        used_vertices.update(face)

        origin = mesh.vertices[face[0]]
        face_normal = None
        for offset in range(1, len(face) - 1):
            b = mesh.vertices[face[offset]]
            c = mesh.vertices[face[offset + 1]]
            ab = (b[0] - origin[0], b[1] - origin[1], b[2] - origin[2])
            ac = (c[0] - origin[0], c[1] - origin[1], c[2] - origin[2])
            normal = _cross(ab, ac)
            area2 = math.sqrt(_dot(normal, normal))
            if area2 <= _FACE_AREA2_MIN:
                fail("geometry_invalid")
            if face_normal is None:
                face_normal = normal
            signed_volume += _dot(origin, _cross(b, c)) / 6.0

        center = tuple(
            sum(mesh.vertices[index][axis] for index in face) / len(face)
            for axis in range(3)
        )
        if _dot(face_normal, center) <= _VOLUME_MIN_M3:
            fail("geometry_invalid")

        for a, b in zip(face, face[1:] + face[:1]):
            edge = (a, b)
            if edge in directed_edges:
                fail("geometry_invalid")
            directed_edges.add(edge)
            undirected_edges.add((min(a, b), max(a, b)))

    if used_vertices != set(range(len(mesh.vertices))):
        fail("geometry_invalid")
    if any((b, a) not in directed_edges for a, b in directed_edges):
        fail("geometry_invalid")
    if len(directed_edges) != 2 * len(undirected_edges):
        fail("geometry_invalid")
    if signed_volume <= _VOLUME_MIN_M3:
        fail("geometry_invalid")

    dimensions = _measured_dimensions(mesh.vertices)
    if any(abs(actual - expected) > TOL_MM
           for actual, expected in zip(dimensions, mesh.expected_dimensions_mm)):
        fail("geometry_invalid")

    euler = len(mesh.vertices) - len(undirected_edges) + len(mesh.faces)
    if euler != 2:
        fail("geometry_invalid")

    return MeshMetrics(
        vertex_count=len(mesh.vertices),
        edge_count=len(undirected_edges),
        face_count=len(mesh.faces),
        dimensions_mm=dimensions,
        signed_volume_mm3=round(signed_volume * 1_000_000_000.0, 6),
        euler_characteristic=euler,
    )


def generate_mesh(operation, args):
    """Build and validate a deterministic mesh from a strict K06a payload."""
    payload = validate_payload(operation, args)
    fixed = dict(get_spec(operation).fixed_parameters)

    if operation == "create_box":
        vertices, faces = _box(payload)
    elif operation == "create_cylinder":
        vertices, faces = _cylinder(payload, fixed["segments"])
    elif operation == "create_cone":
        vertices, faces = _cone(payload, fixed["segments"])
    elif operation == "create_uv_sphere":
        vertices, faces = _uv_sphere(payload, fixed["segments"], fixed["rings"])
    else:
        fail("unknown_operation")

    mesh = MeshData(
        operation=operation,
        vertices=tuple(tuple(float(value) for value in vertex) for vertex in vertices),
        faces=tuple(tuple(face) for face in faces),
        expected_dimensions_mm=_expected_dimensions(operation, payload),
    )
    validate_mesh_data(mesh)
    return mesh


def measure_mesh(mesh):
    """Return independently measured topology and dimensions after validation."""
    return validate_mesh_data(mesh)
