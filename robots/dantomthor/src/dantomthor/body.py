"""The faceted hull as planes: corners are where planes meet, so an offset copy (the inside) stays exactly parallel."""
import build123d as bd
import numpy as np

from . import params as P

BIG = 300.0


def flip(p):
    return (-p[0], *p[1:])


def through(a, b, c, inside=(0.0, 0.0, 10.0)):
    """Plane (n, d) through three points, n pointing out of the hull."""
    a, b, c = (np.asarray(p, float) for p in (a, b, c))
    n = np.cross(b - a, c - a)
    n /= np.linalg.norm(n)
    if n @ (np.asarray(inside) - a) > 0:
        n = -n
    return n, float(n @ a)


def level(p, q):
    """Plane through two points of the side view and parallel to X."""
    return through(p, q, (p[0] + P.RUN, *p[1:]))


def meet(*planes):
    """The point on the first three planes; any further one passes through it on the outside, and nearly so on an offset copy."""
    n, d = np.array([p[0] for p in planes[:3]]), np.array([p[1] for p in planes[:3]])
    return tuple(np.linalg.solve(n, d))


def hull_planes():
    stern = (P.STERN[0], P.STERN[1], P.SEAM_Z)
    top = level(P.TOWER_REAR, P.TOWER_FRONT)
    second, third = level(P.TOWER_FRONT, P.BROW), level(P.BROW, P.CHEEK)
    side, shelf = through(P.TOWER_REAR, P.CHEEK, P.SHELF_TOP), through(P.ELBOW, P.SHELF_REAR, P.SHELF_TOP)
    flank = through(P.SHELF_REAR, P.TAIL, P.HIP)
    fore = through(P.CHEEK, P.NOSE, P.HIP)
    out = {"top": top, "second": second, "third": third, "slope": level(P.CHEEK, P.NOSE), "side": side, "shelf": shelf,
           "flank": flank, "fore": fore, "bevel": through(P.TOWER_FRONT, P.BROW, P.CHEEK), "rear": level(P.TOWER_REAR, stern),
           "quarter": through(P.TOWER_REAR, P.SHELF_TOP, stern), "haunch": through(P.SHELF_TOP, P.SHELF_REAR, P.TAIL),
           "corner": through(P.SHELF_TOP, P.TAIL, stern)}
    side_at = (0.0, 1.0, 0.0), P.SHELF_SIDE_Y
    outer = meet(shelf, flank, side_at)
    out["gusset"] = through(meet(side, shelf, fore), outer, P.HIP)
    return out


def polyhedron(corners, faces):
    """Solid from named corners and outward or inward loops; loops that are not flat are split into triangles."""
    made = []
    for loop in faces:
        pts = [bd.Vector(*corners[c]) for c in loop]
        n = max(((pts[i] - pts[0]).cross(pts[i + 1] - pts[0]) for i in range(1, len(pts) - 1)), key=lambda v: v.length).normalized()
        flat = all(abs((p - pts[0]).dot(n)) < 1e-5 for p in pts)
        for tri in ([pts] if flat else [[pts[0], pts[i], pts[i + 1]] for i in range(1, len(pts) - 1)]):
            made.append(bd.Face(bd.Wire.make_polygon(tri, close=True)))
    solid = bd.Solid(bd.Shell(made))
    return solid if solid.volume > 0 else bd.Solid(solid.wrapped.Reversed())


# corner name -> planes that meet there (right half)
CORNERS = {"tower_rear": ("top", "rear", "side", "quarter"), "crown": ("top", "bevel", "side"), "tower_front": ("top", "second", "bevel"),
           "brow": ("second", "third", "bevel"), "cheek": ("slope", "fore", "third", "bevel", "side"),
           "elbow": ("side", "shelf", "fore", "gusset"), "outer": ("shelf", "flank", "gusset"),
           "shelf_rear": ("shelf", "flank", "haunch"), "shelf_top": ("side", "shelf", "haunch", "quarter", "corner"),
           "hip": ("floor", "flank", "fore", "gusset"), "tail": ("floor", "flank", "haunch", "corner"),
           "stern": ("floor", "rear", "quarter", "corner"), "nose": ("floor", "slope", "fore")}
SIDE_FACES = [("crown", "tower_front", "brow", "cheek"), ("tower_rear", "crown", "cheek", "elbow", "shelf_top"),
              ("elbow", "outer", "shelf_rear", "shelf_top"), ("elbow", "hip", "outer"), ("outer", "hip", "tail", "shelf_rear"),
              ("cheek", "nose", "hip", "elbow"), ("tower_rear", "shelf_top", "stern"), ("shelf_top", "shelf_rear", "tail"),
              ("shelf_top", "tail", "stern")]
CROSS_FACES = [("tower_rear", "crown", "tower_front"), ("tower_front", "brow"), ("brow", "cheek"), ("cheek", "nose"),
               ("tower_rear", "stern"), ("stern", "tail", "hip", "nose")]


def upper(inset=0.0):
    """Hull above the seam plane, `inset` inside the outer skin. The inside runs past the seam."""
    planes = {k: (n, d - inset) for k, (n, d) in hull_planes().items()}
    planes["floor"] = np.array([0.0, 0.0, 1.0]), P.SEAM_Z - (P.RUN if inset else 0.0)
    right = {k: meet(*(planes[p] for p in v)) for k, v in CORNERS.items()}
    pts = {**right, **{k + "'": flip(v) for k, v in right.items()}}
    faces = list(SIDE_FACES) + [tuple(c + "'" for c in f) for f in SIDE_FACES]
    faces += [(*f, *(c + "'" for c in reversed(f))) for f in CROSS_FACES]
    return polyhedron(pts, faces)


def prism_z(points, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def apron(inset=0.0):
    """Front of the shell below the level seam: the long slope and its two flanks carried on down to the scoop bed."""
    planes = hull_planes()
    low, top = (P.BED_Z - P.RUN, P.SEAM_Z - P.RUN / 2) if inset else (P.BED_Z, P.SEAM_Z)
    slab = bd.Pos(0, P.HIP[1] - 3 * inset + BIG / 2, (low + top) / 2) * bd.Box(BIG, BIG, top - low)
    for n, d in (planes["fore"], planes["flank"], planes["gusset"]):
        slab -= half_space((n, d - inset)) + half_space(((-n[0], n[1], n[2]), d - inset))
    slab -= half_space((planes["slope"][0], planes["slope"][1] - inset))
    return slab


def base_ring(inset=0.0):
    """Plan of the base's upright walls: right half, front to rear, mirrored."""
    planes = hull_planes()
    toe = meet(planes["fore"], ((0.0, 0.0, 1.0), P.BED_Z), ((0.0, 1.0, 0.0), P.SEAM_END_Y))
    right = [toe[:2], P.HIP[:2], P.TAIL[:2], P.STERN]
    ring = bd.make_face(bd.Polyline(*[(*map(float, p), 0.0) for p in (*right, *(flip(q) for q in reversed(right)))], close=True))
    return bd.offset(ring, -inset, kind=bd.Kind.INTERSECTION) if inset else ring


def half_space(plane):
    """Everything outside a plane."""
    n, d = (np.asarray(v, float) for v in plane)
    return bd.Plane(origin=tuple(n * d), z_dir=tuple(n)) * bd.Pos(0, 0, BIG) * bd.Box(4 * BIG, 4 * BIG, 2 * BIG)


def seam_cut(gap=0.0):
    """Everything below the seam: level at the rear, sloping down in front of the hips, then level on the scoop bed."""
    z = P.SEAM_Z + gap
    pts = [(-BIG, -BIG), (-BIG, z), (P.HIP[1], z), (P.SEAM_END_Y, P.BED_Z + gap), (BIG, P.BED_Z + gap), (BIG, -BIG)]
    return bd.Pos(-BIG, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*pts, close=True)), 2 * BIG)


def hull(inset=0.0):
    """Outer body above the seam."""
    return (upper(inset) + apron(inset)) - seam_cut(-P.RUN if inset else 0.0)


def base_block(inset=0.0, z0=P.BELLY_Z):
    """Outer body below the seam."""
    return bd.Pos(0, 0, z0) * bd.extrude(base_ring(inset), P.SEAM_Z - z0) & seam_cut()
