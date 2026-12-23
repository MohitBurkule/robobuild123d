"""Small solid helpers shared by the Dragoon part builders (world frame)."""

import math

import build123d as bd


def box(x0, x1, y0, y1, z0, z1):
    x0, x1 = sorted((x0, x1))
    return bd.Solid.make_box(x1 - x0, y1 - y0, z1 - z0).moved(bd.Location((x0, y0, z0)))


def slab(yz, x0, x1, fillet=0.0):
    """Outline in (y, z) extruded from x0 to x1."""
    x0, x1 = sorted((x0, x1))
    sk = bd.Plane.YZ.offset(x0) * bd.Polygon(*yz, align=None)
    if fillet:
        sk = bd.fillet(sk.vertices(), fillet)
    return bd.extrude(sk, x1 - x0, dir=(1, 0, 0)).solid()


def rod(at, axis, r, length):
    return bd.Solid.make_cylinder(r, length, bd.Plane(origin=at, z_dir=axis))


def fuse(*solids):
    out = solids[0]
    for s in solids[1:]:
        out = out.fuse(s)
    return out


def flip(solid):
    """The robot-left twin of a robot-right part."""
    return bd.mirror(solid, about=bd.Plane.YZ)


def one(shape):
    """A boolean result as its single solid."""
    s = shape.clean().solids()
    if len(s) != 1:
        raise ValueError(f"expected one solid, got {len(s)} (volumes {[round(x.volume, 1) for x in s]})")
    return s[0]


def blend(s, picks, radius):
    """picks: midpoints; the edges are looked up again because every blend renews them."""
    if not picks:
        return s
    es = [e for e in s.edges() if any((e.position_at(0.5) - p).length < 0.01 for p in picks)]
    if es:
        try:
            t = s.fillet(radius, es)
            if t.is_valid and len(t.solids()) == 1:
                return t.solids()[0]
        except Exception:  # noqa: BLE001  OpenCascade raises many types for "no blend here"
            pass
    if len(picks) == 1:
        return s
    h = len(picks) // 2
    return blend(blend(s, picks[:h], radius), picks[h:], radius)


def soften(solid, radius):
    """Round every inner (concave) edge, where a crack would start."""
    for r in (radius, radius, radius / 2):  # a blend can fail next to an edge that is still sharp: go over what is left
        solid = blend(solid, [e.position_at(0.5) for e in inner_edges(solid)], r)
    return solid


def inner_edges(solid, min_turn=45.0):
    """Straight concave edges that turn more than `min_turn` degrees."""
    def concave(e, n1, n2):
        mid = e.position_at(0.5)
        return solid.is_inside(mid + (n1 - n2) * 0.02) and solid.is_inside(mid + (n2 - n1) * 0.02)

    return turning_edges(solid, concave, min_turn)


def turning_edges(solid, wanted, min_turn=45.0):
    """Straight edges between two faces that turn more than `min_turn` degrees and pass `wanted(edge, n1, n2)`."""
    faces = {}
    for f in solid.faces():
        for e in f.edges():
            faces.setdefault(hash(e), []).append((f, e))
    out = []
    for pair in faces.values():
        if len(pair) != 2 or pair[0][1].geom_type != bd.GeomType.LINE:
            continue
        e = pair[0][1]
        n1, n2 = (f.normal_at(e.position_at(0.5)) for f, _ in pair)
        if math.degrees(math.acos(max(-1.0, min(1.0, n1.dot(n2))))) > min_turn and wanted(e, n1, n2):
            out.append(e)
    return out


def round_void(void, radius):
    """Round the long upright outer corners of a cutter, so that the pocket it leaves has round inner corners."""
    def upright(e, n1, n2):
        mid = e.position_at(0.5)
        return e.length > 3 * radius and abs(e.tangent_at(0.5).Z) > 1 - 1e-6 and not void.is_inside(mid + (n1 - n2) * 0.02)

    return blend(void, [e.position_at(0.5) for e in turning_edges(void, upright)], radius)
