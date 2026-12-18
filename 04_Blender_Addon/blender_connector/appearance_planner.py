"""K06e1 typed material/modifier planner and evaluated geometry verifier.

Pure Python; only trusted local snapshots and trusted K06b creation evidence
are accepted. No bpy, approval, mutation, runtime/transport registration.
First gate: exactly one decoration of an exclusively owned pristine primitive.
"""
from dataclasses import asdict, dataclass
import json
import math
import struct
from types import MappingProxyType

from .primitive_geometry import generate_mesh
from .transform_planner import _validate_snapshot, MAX_REVISION
from .write_gate import digest, fail, uuid4_text

SCHEMA_VERSION = 1
TOL_MM = 0.01
MAX_EVAL_VERTICES = 1024
MAX_EVAL_FACES = 2048
MAX_EVAL_LOOPS = 8192


@dataclass(frozen=True)
class Field:
    name: str
    minimum: float
    maximum: float
    integer: bool = False


@dataclass(frozen=True)
class Spec:
    operation: str
    fields: tuple


_SPECS = {
    "assign_material": Spec("assign_material", (
        Field("red", 0., 1.), Field("green", 0., 1.), Field("blue", 0., 1.),
        Field("metallic", 0., 1.), Field("roughness", 0., 1.))),
    "add_bevel": Spec("add_bevel", (
        Field("width_mm", .1, 5.), Field("segments", 1, 4, True))),
    "add_triangulate": Spec("add_triangulate", ()),
}
REGISTRY = MappingProxyType(_SPECS)
del _SPECS


def operation_names():
    return tuple(sorted(REGISTRY))


def describe_operations():
    return tuple({"operation": name, "schema_version": SCHEMA_VERSION,
                  "fields": tuple(asdict(field) for field in REGISTRY[name].fields)}
                 for name in operation_names())


def validate_payload(operation, args):
    if type(operation) is not str or operation not in REGISTRY:
        fail("unknown_operation")
    fields = REGISTRY[operation].fields
    if (type(args) is not dict or any(type(key) is not str for key in args)
            or set(args) != {"request_id", "object_id", "expected_revision",
                             *(field.name for field in fields)}):
        fail("invalid_input")
    if not uuid4_text(args["request_id"]) or not uuid4_text(args["object_id"]):
        fail("invalid_input")
    rev = args["expected_revision"]
    if type(rev) is not int or not 1 <= rev < MAX_REVISION:
        fail("invalid_input")
    out = {"schema_version": SCHEMA_VERSION, "operation": operation,
           "request_id": args["request_id"], "object_id": args["object_id"],
           "expected_revision": rev}
    for field in fields:
        value = args[field.name]
        if (type(value) not in ((int,) if field.integer else (int, float))
                or not field.minimum <= value <= field.maximum
                or not math.isfinite(value)):
            fail("invalid_input")
        out[field.name] = int(value) if field.integer else float(value) or 0.
    return out


def _f32(value):
    number = struct.unpack("f", struct.pack("f", value))[0]
    return number or 0.


def _edges(faces):
    return tuple(sorted({tuple(sorted((a,b))) for face in faces
                         for a,b in zip(face, face[1:] + face[:1])}))


def primitive_evidence(operation, args):
    """Canonical actual K06b/K06d float32 mesh fingerprint and topology."""
    mesh = generate_mesh(operation, args)
    vertices = tuple(tuple(_f32(x) for x in v) for v in mesh.vertices)
    faces = mesh.faces
    return vertices, faces, digest({"vertices": vertices, "faces": faces,
                                    "edges": _edges(faces)})


def _dimensions(vertices):
    return tuple((max(v[i] for v in vertices) - min(v[i] for v in vertices)) * 1000
                 for i in range(3))


@dataclass(frozen=True)
class AppearancePlan:
    operation: str
    object_id: str
    collection_id: str
    expected_revision: int
    next_revision: int
    primitive: str
    base_signature: str
    snapshot_hash: str
    payload_json: str
    parameters_json: str
    vertex_cap: int
    face_cap: int
    plan_hash: str


def _plan_digest(plan):
    body = asdict(plan)
    del body["plan_hash"]
    return digest(body)


def _canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)


def plan_appearance(operation, args, snapshot, primitive, creation_args):
    """Bind operation to a pristine, exclusively owned K06b mesh.

    The primitive and creation_args must come from trusted local creation
    evidence. They are not additional remotely supplied operation fields.
    """
    payload = validate_payload(operation, args)
    state = _validate_snapshot(snapshot)
    if payload["object_id"] != state.object_id:
        fail("wrong_object")
    if payload["expected_revision"] != state.revision:
        fail("stale_revision")
    vertices, faces, signature = primitive_evidence(primitive, creation_args)
    if (signature != state.mesh_signature
            or any(abs(a-b) > TOL_MM for a,b in zip(
                _dimensions(vertices), state.local_dimensions_mm))):
        fail("geometry_mismatch")
    vcap, fcap = len(vertices), len(faces)
    if operation == "assign_material":
        params = {"base_color": [payload[k] for k in ("red", "green", "blue")] + [1.],
                  "metallic": payload["metallic"], "roughness": payload["roughness"],
                  "material_name": "BC_K06E_" + payload["request_id"]}
    elif operation == "add_bevel":
        if primitive != "create_box" or state.scale != (1.,1.,1.):
            fail("unsupported_geometry")
        # Keep the bevel far from overlap limits; width is local offset in mm.
        if payload["width_mm"] > min(_dimensions(vertices)) / 4:
            fail("modifier_out_of_bounds")
        params = {"type": "BEVEL", "width_m": payload["width_mm"] / 1000,
                  "segments": payload["segments"], "profile": .5, "affect": "EDGES",
                  "offset_type": "OFFSET", "limit_method": "ANGLE",
                  "angle_limit": math.pi / 6, "use_clamp_overlap": True}
        # Conservative topology allowance restricted to a single eight-vertex box.
        vcap = fcap = 512
    else:
        params = {"type": "TRIANGULATE", "quad_method": "FIXED",
                  "ngon_method": "CLIP", "min_vertices": 4}
        fcap = sum(len(face) - 2 for face in faces)
    if vcap > MAX_EVAL_VERTICES or fcap > MAX_EVAL_FACES:
        fail("limit_reached")
    plan = AppearancePlan(operation, state.object_id, state.collection_id,
                          state.revision, state.revision+1, primitive, signature,
                          digest(asdict(state)), _canonical(payload), _canonical(params),
                          vcap, fcap, "")
    return AppearancePlan(**{**asdict(plan), "plan_hash": _plan_digest(plan)})


def _volume_mm3(vertices, faces):
    """Validate closed oriented manifold and return signed volume."""
    directed = set()
    used = set()
    volume = 0.
    for face in faces:
        if (type(face) is not tuple or not 3 <= len(face) <= 64
                or any(type(i) is not int or not 0 <= i < len(vertices) for i in face)
                or len(set(face)) != len(face)):
            fail("geometry_invalid")
        used.update(face)
        for edge in zip(face, face[1:] + face[:1]):
            if edge in directed:
                fail("geometry_invalid")
            directed.add(edge)
        a = vertices[face[0]]
        for j in range(1,len(face)-1):
            b,c = vertices[face[j]], vertices[face[j+1]]
            ab,ac = tuple(b[i]-a[i] for i in range(3)), tuple(c[i]-a[i] for i in range(3))
            cross = (ab[1]*ac[2]-ab[2]*ac[1], ab[2]*ac[0]-ab[0]*ac[2],
                     ab[0]*ac[1]-ab[1]*ac[0])
            if sum(x*x for x in cross) <= 1e-28:
                fail("geometry_invalid")
            volume += sum(x*y for x,y in zip(a,cross))/6
    if (len(used) != len(vertices) or any((b,a) not in directed for a,b in directed)
            or volume <= 0):
        fail("geometry_invalid")
    return volume * 1e9


def verify_evaluated(plan, primitive, creation_args, vertices, faces):
    """Verify bounded actual evaluated mesh supplied by trusted offline host.

    Not a material/modifier property readback; the host must independently
    verify those exact properties, ownership, base mesh and object revision.
    """
    if type(plan) is not AppearancePlan or plan.plan_hash != _plan_digest(plan):
        fail("commit_mismatch")
    base_v, base_f, base_sig = primitive_evidence(primitive, creation_args)
    if primitive != plan.primitive or base_sig != plan.base_signature:
        fail("commit_mismatch")
    if (type(vertices) is not tuple or type(faces) is not tuple
            or not 1 <= len(vertices) <= min(plan.vertex_cap, MAX_EVAL_VERTICES)
            or not 1 <= len(faces) <= min(plan.face_cap, MAX_EVAL_FACES)
            or any(type(v) is not tuple or len(v) != 3
                   or any(type(x) not in (int,float) or not -1. <= x <= 1.
                          or not math.isfinite(x) for x in v) for v in vertices)
            or any(type(f) is not tuple or len(f) > 64 for f in faces)
            or sum(map(len,faces)) > MAX_EVAL_LOOPS):
        fail("geometry_invalid")
    if len(set(vertices)) != len(vertices):
        fail("geometry_invalid")
    dims = _dimensions(vertices)
    base_dims = _dimensions(base_v)
    if any(abs(a-b) > TOL_MM for a,b in zip(dims,base_dims)):
        fail("commit_mismatch")
    volume = _volume_mm3(vertices, faces)
    base_volume = _volume_mm3(base_v, base_f)
    if plan.operation == "assign_material":
        if vertices != base_v or faces != base_f:
            fail("commit_mismatch")
    elif plan.operation == "add_triangulate":
        if (len(vertices) != len(base_v) or set(vertices) != set(base_v)
                or len(faces) != plan.face_cap or any(len(f) != 3 for f in faces)
                or abs(volume-base_volume) > max(1e-5,base_volume*1e-5)):
            fail("commit_mismatch")
        # Verify each evaluated triangle is a subdivision of one source polygon.
        vertex_index = {co:i for i,co in enumerate(base_v)}
        incidence = [set() for _ in base_v]
        for index, face in enumerate(base_f):
            for vertex in face:
                incidence[vertex].add(index)
        counts = [0] * len(base_f)
        for face in faces:
            a,b,c = (vertex_index[vertices[i]] for i in face)
            matches = incidence[a] & incidence[b] & incidence[c]
            if len(matches) != 1:
                fail("commit_mismatch")
            counts[next(iter(matches))] += 1
        if counts != [len(face)-2 for face in base_f]:
            fail("commit_mismatch")
    elif plan.operation == "add_bevel":
        if (len(vertices) <= len(base_v) or len(faces) <= len(base_f)
                or not 0 < volume < base_volume):
            fail("commit_mismatch")
        # Verify that the bevel offset is present on each pair of principal faces.
        width = json.loads(plan.parameters_json)["width_m"] * 1000
        half = [x/2 for x in base_dims]
        for a in range(3):
            for b in range(3):
                if a == b:
                    continue
                if not all(any(abs(v[a]*1000-sign*half[a]) <= TOL_MM
                               and abs(abs(v[b]*1000)-(half[b]-width)) <= TOL_MM
                               for v in vertices) for sign in (-1,1)):
                    fail("commit_mismatch")
    else:
        fail("unknown_operation")
    return {"vertices": len(vertices), "faces": len(faces),
            "dimensions_mm": dims, "signed_volume_mm3": volume}
