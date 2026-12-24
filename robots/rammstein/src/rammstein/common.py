"""Rammstein: solids and corner rounding that several of the printed parts use."""
import build123d as bd

from robot.cad.parts_lib import span as slab

from . import params as P

TOL = 1e-3                    # two edges or faces closer than this are the same
UP = 0.5                      # a face whose normal rises more than this looks up


def prism_yz(points, x0, x1):
    """(y, z) outline extruded from x0 to x1."""
    face = bd.make_face(bd.Polyline(*[(x0, y, z) for y, z in points], close=True))
    return bd.extrude(face, x1 - x0, dir=(1, 0, 0))


def holes(points, r, z0, z1):
    return [bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0) for x, y in points]


def insert_bore(depth):
    """Bore for a heat-set insert that ends at the origin, entered from -z; past the insert it tapers to screw clearance."""
    taper = 2 * (P.INSERT_R - P.M2_CLEAR)
    return (bd.Pos(0, 0, -depth / 2) * bd.Cylinder(P.INSERT_R, depth) + bd.Pos(0, 0, taper / 2) * bd.Cone(P.INSERT_R, P.M2_CLEAR, taper)
            + bd.Pos(0, 0, P.INSERT_L / 2) * bd.Cylinder(P.M2_CLEAR, P.INSERT_L))


def concave_edges(part, keep=lambda e: True):
    """Straight inside edges between two flat faces."""
    owners = {}
    for f in part.faces():
        for e in f.edges():
            owners.setdefault(e, []).append(f)
    out = []
    probe = 0.02
    for e, fs in owners.items():
        if len(fs) != 2 or e.geom_type != bd.GeomType.LINE or any(f.geom_type != bd.GeomType.PLANE for f in fs):
            continue
        m, t = e.position_at(0.5), e.tangent_at(0.5)
        n0, n1 = (f.normal_at(m) for f in fs)
        d = t.cross(n0)
        if not fs[0].is_inside(m + d * probe):
            d = -d
        if d.dot(n1) > probe and keep(e):
            out.append(e)
    return out


def soften(part, keep=lambda e: True, r=P.CORNER_R):
    """Fillet every inside edge that takes the radius; the rest stay as they are."""
    for e in concave_edges(part, keep):
        c = e.center()
        same = [x for x in part.edges() if (x.center() - c).length < 1e-4 and abs(x.length - e.length) < 1e-3]
        try:
            q = bd.fillet(same, r)
        except (ValueError, RuntimeError):
            continue
        if q.is_valid and len(q.solids()) == len(part.solids()):
            part = q
    return part


def rounded_slab(*box, axis=bd.Axis.Z, r=P.CORNER_R):
    """Cutter whose pocket corners along `axis` come out round."""
    b = slab(*box)
    return bd.fillet(b.edges().filter_by(axis), r)


def round_floor(part, z, r):
    """Fillet where walls and posts stand on a floor whose top is at `z`."""
    floors = [f for f in part.faces() if abs(f.center().Z - z) < TOL and f.normal_at().Z > UP]
    rising = {e for f in part.faces() if f not in floors and f.bounding_box().max.Z > z + r and f.bounding_box().min.Z > z - TOL
              for e in f.edges()}
    chains = []
    for e in rising:
        if abs(e.center().Z - z) > TOL or not any(e in f.edges() for f in floors):
            continue
        ends = {tuple(round(c, 3) for c in v) for v in (e @ 0, e @ 1)}
        touching = [c for c in chains if c[1] & ends]
        chains = [c for c in chains if c not in touching]
        chains.append((sum((c[0] for c in touching), [e]), ends.union(*(c[1] for c in touching))))
    for chain, _ in chains:
        mine = [e for e in part.edges() if any((e.center() - k.center()).length < TOL for k in chain)]
        for radius in (r, r / 2):
            try:
                q = bd.fillet(mine, radius)
            except (ValueError, RuntimeError):
                continue
            if q.is_valid and len(q.solids()) == len(part.solids()):
                part = q
                break
    return part
