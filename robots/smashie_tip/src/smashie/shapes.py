"""Small drawing helpers: boxes by limits, side profiles, discs across the robot."""
import build123d as bd

NOTCH_DEG = 40.0   # shallower bends are not notches
NEAR = 2.0         # an edge shortened by a neighbour's fillet still counts as the same edge


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def rod_x(x0, x1, y, z, r):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def rod_z(x, y, z0, z1, r):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def side(points, x0, x1):
    """A profile drawn in (y, z), extruded from x0 to x1."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def sheet_yz(sketch, x0, x1, y, z):
    """A sketch in (y, z) round the point (y, z), extruded from x0 to x1."""
    return bd.Pos(x0, y, z) * bd.extrude(bd.Plane.YZ * sketch, x1 - x0)


def mirror_x(solid):
    return bd.mirror(solid, bd.Plane.YZ)



def round_notches(sketch, r, notch=True):
    """Round the inside corners of a sketch (or, with notch=False, its outside corners); a corner too tight for r stays."""
    for p in [bd.Vector(v) for v in sketch.vertices() if _is_notch(sketch, v) == notch]:
        v = min(sketch.vertices(), key=lambda v: (bd.Vector(v) - p).length)
        try:
            out = bd.fillet([v], r)
        except Exception:  # noqa: BLE001 - neighbour corner too close
            continue
        sketch = out if out.area > 0 else sketch
    return sketch


def _is_notch(sketch, v, reach=0.05, n=24):
    ring = [bd.Vector(v) + bd.Vector(reach, 0).rotate(bd.Axis.Z, 360 * i / n) for i in range(n)]
    return sum(any(f.is_inside(q) for f in sketch.faces()) for q in ring) > n / 2


def _concave(solid, edge, faces, probe=0.02):
    """True for an edge where two faces meet in a notch: stepping out of one and into the other lands in material."""
    p = edge.position_at(0.5)
    a, b = (f.normal_at(p) for f in faces)
    return a.get_angle(b) > NOTCH_DEG and solid.is_inside(p + (a - b) * probe)


def concave_edges(solid):
    owners = {}
    for f in solid.faces():
        for e in f.edges():
            owners.setdefault(e, []).append(f)
    return [e for e, fs in owners.items() if len(fs) == 2 and _concave(solid, e, fs)]


def touches(edge, centre, size, gap):
    """True when the edge's box comes within `gap` of a part's box."""
    b = edge.bounding_box()
    return all(lo - gap < c + s / 2 and hi + gap > c - s / 2 for lo, hi, c, s in zip(b.min, b.max, centre, size))


def ease(solid, radii, keep=lambda e: False):
    """Round the notches of a printed part with the first radius that builds; an edge OCC cannot round, or one `keep`
    names, stays as it is."""
    notches = [e for e in concave_edges(solid) if not keep(e)]
    for r in radii:                       # corners that meet each other only round together
        out = _try_fillet(solid, notches, r) if notches else None
        if out is not None:
            return out
    for p in [e.position_at(0.5) for e in notches]:
        for r in radii:
            edge = min(solid.edges(), key=lambda e: (e.position_at(0.5) - p).length)
            out = _try_fillet(solid, [edge], r) if (edge.position_at(0.5) - p).length < NEAR else None
            if out is not None:
                solid = out
                break
    return solid


def _try_fillet(solid, edges, r):
    try:
        out = solid.fillet(r, edges)
    except Exception:  # noqa: BLE001 - OCC refuses fillets that run into a neighbour
        return None
    return out if out.is_valid and len(out.solids()) == 1 else None
