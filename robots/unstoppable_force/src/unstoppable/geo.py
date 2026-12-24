"""Small CAD helpers: boxes, bars along x, plan and side outlines, and rounding of a print's inside corners."""
import build123d as bd

from . import params as P


def cbox(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def cyl_x(r, x0, x1, y=0.0, z=0.0):
    x0, x1 = sorted((x0, x1))
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def side_plate(sketch, x0, x1):
    """Flat sketch read as (y, z), extruded along x between x0 and x1."""
    x0, x1 = sorted((x0, x1))
    return bd.extrude(bd.Plane.YZ.offset(x0) * sketch, x1 - x0)


def polygon(*pts):
    return bd.make_face(bd.Polyline(*pts, close=True))


def plan(sketch, z0, z1):
    return bd.extrude(bd.Pos(0, 0, z0) * sketch, z1 - z0, dir=(0, 0, 1))


def corners(face, outside):
    """Vertices of a flat face where its outline turns outwards (outside) or inwards."""
    out = []
    for w in face.wires():
        edges = w.edges()
        for v in w.vertices():
            p = v.to_vector() if hasattr(v, "to_vector") else bd.Vector(v.X, v.Y, v.Z)
            ways = []
            for e in edges:
                for at, away in ((0, 1), (1, -1)):
                    if (e.position_at(at) - p).length < P.EPS:
                        ways.append(e.tangent_at(at) * away)
            if len(ways) != 2 or ways[0].get_angle(ways[1]) > 180 - P.CORNER_TURN / 2:
                continue
            if face.is_inside(p + (ways[0] + ways[1]).normalized() * P.EPS, P.EPS / 10) == outside:
                out.append(v)
    return out


def opened(sketch, r=P.UPRIGHT_R):
    """Sketch with its outside corners rounded: a cutter shaped like this leaves no sharp inside corner."""
    return rounded(sketch, r, True)


def closed(sketch, r=P.UPRIGHT_R):
    """Sketch with its inside corners rounded."""
    return rounded(sketch, r, False)


def rounded(sketch, r, outside):
    out = bd.Sketch()
    for f in sketch.faces():
        f = f if f.normal_at().Z > 0 else -f
        for p in [bd.Vector(v.X, v.Y, v.Z) for v in corners(f, outside)]:
            try:
                f = f.fillet_2d(r, [min(f.vertices(), key=lambda v: (bd.Vector(v.X, v.Y, v.Z) - p).length)])
            except ValueError:      # edges too short for this radius
                LEFT.append((r, tuple(round(c, 1) for c in p)))
        out += f
    return out


LEFT = []          # corners that could not be rounded, for debugging


def for_side(s, solid):
    return solid if s > 0 else bd.mirror(solid, about=bd.Plane.YZ)


def both(solid):
    return solid + for_side(-1, solid)


def notches(solid):
    """Inside corners sharper than CORNER_TURN."""
    faces = {}
    for f in solid.faces():
        for e in f.edges():
            faces.setdefault(e, []).append(f)
    out = []
    for e, pair in faces.items():
        if len(pair) != 2:
            continue
        p = e.position_at(0.5)
        n1, n2 = (f.normal_at(p) for f in pair)
        if n1.get_angle(n2) < P.CORNER_TURN:
            continue
        u = n1.cross(e.tangent_at(0.5))
        if not pair[0].is_inside(p + u * P.EPS, P.EPS / 10):
            u = u * -1
        if u.dot(n2) > P.EPS:
            out.append(e)
    return out


def soften(part, r=P.CORNER_R):
    """Round every inside corner of a print in one kernel call; edges the kernel refuses together are found by halving."""
    solid = part.solids()[0]

    def rounded(group):
        try:
            new = solid.fillet(r, group)
        except Exception:  # noqa: BLE001 - the kernel refuses some sets of corners
            return None
        return new if new.is_valid and len(new.solids()) == 1 and abs(new.volume / solid.volume - 1) < 0.2 else None

    best, taken, queue = solid, [], [notches(solid)]
    while queue:
        group = queue.pop(0)
        new = rounded(taken + group) if group else None
        if new is not None:
            best, taken = new, taken + group
        elif len(group) > 1:
            half = len(group) // 2
            queue[:0] = [group[:half], group[half:]]
        elif group:
            LEFT.append((r, tuple(round(c, 1) for c in group[0].position_at(0.5))))
    return best if r < P.CORNER_R else soften(best, r * P.CORNER_RETRY)
