"""Small geometry helpers: extrusions in the robot frame, line offsets, half spaces and inside-corner rounding."""
import math

import build123d as bd

EPS = 0.5
SPLIT_TOL = 0.003       # volume integrals of spline faces are only this exact
BIG = 150.0
C, LO = bd.Align.CENTER, bd.Align.MIN
PROBE = 0.05
MIN_TURN = math.sin(math.radians(40.0))      # shallower corners carry no notch stress worth a fillet


def ccw(pts):
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, list(pts[1:]) + [pts[0]]))
    return list(pts) if area > 0 else list(pts)[::-1]


def yz(pts, x0, x1):
    """Side outline (y, z) extruded from x0 to x1."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.Polygon(*ccw(pts), align=None), amount=x1 - x0)


def xz(pts, y0, y1):
    """Front outline (x, z) extruded from y0 to y1."""
    flipped = [(-x, z) for x, z in pts]        # Plane(+Y normal) has its x axis along -X
    plane = bd.Plane(origin=(0, y0, 0), x_dir=(-1, 0, 0), z_dir=(0, 1, 0))
    return bd.extrude(plane * bd.Polygon(*ccw(flipped), align=None), amount=y1 - y0)


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, x1 - x0)


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, z0) * bd.Cylinder(r, z1 - z0, align=(C, C, LO))


def below(point, normal):
    """Half space on the far side of the plane through `point`; `normal` points out of the solid."""
    return bd.Plane(origin=point, z_dir=normal) * bd.Pos(0, 0, -BIG) * bd.Box(4 * BIG, 4 * BIG, 2 * BIG)


def offset_line(pts, d):
    """Open polyline moved by d to the left of its direction, corners mitred."""
    segs = []
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        k = math.hypot(bx - ax, by - ay)
        nx, ny = -(by - ay) / k, (bx - ax) / k
        segs.append(((ax + d * nx, ay + d * ny), (bx + d * nx, by + d * ny)))
    out = [segs[0][0]]
    for (p, q), (r, s) in zip(segs, segs[1:]):
        out.append(crossing(p, q, r, s))
    return out + [segs[-1][1]]


def crossing(p, q, r, s):
    """Intersection of the lines pq and rs."""
    ux, uy, vx, vy = q[0] - p[0], q[1] - p[1], s[0] - r[0], s[1] - r[1]
    t = ((r[0] - p[0]) * vy - (r[1] - p[1]) * vx) / (ux * vy - uy * vx)
    return p[0] + t * ux, p[1] + t * uy


def height(line, y):
    """z of a (y, z) polyline at y; the end segments run on."""
    pts = sorted(line)
    for (a, za), (b, zb) in zip(pts, pts[1:]):
        if y <= b or (b, zb) == pts[-1]:
            return za + (zb - za) * (y - a) / (b - a)


def mirror_x(p):
    return bd.mirror(p, bd.Plane.YZ)


def both(p):
    return p + mirror_x(p)


def one(p):
    s = p.solids()
    if len(s) != 1:
        raise ValueError(f"part came out as {len(s)} solids: {[(round(k.volume, 1), k.bounding_box()) for k in s]}")
    return s[0]


def cut(p, *tools):
    """p minus each tool in turn; the kernel sometimes returns the part uncut or open, which must not go unseen."""
    for t in tools:
        q = p - t
        if not one(q).is_valid or q.volume > p.volume - PROBE ** 3:
            raise ValueError(f"cut failed at {t.bounding_box()}")
        p = one(q)
    return p


# ------------------------------------------------------------------------------------------- inside corners
def concave(p):
    """Edges where the solid p turns inwards by more than MIN_TURN."""
    faces = {}
    for f in p.faces():
        for e in f.edges():
            faces.setdefault(hash(e), []).append(f)
    out = []
    for e in p.edges():
        pair = faces.get(hash(e), [])
        if len(pair) != 2 or e.length < PROBE:
            continue
        mid = e.position_at(0.5)
        n1, n2 = (f.normal_at(mid) for f in pair)
        t = n1.cross(e.tangent_at(0.5)).normalized()
        if pair[0].distance_to(mid + t * PROBE) > pair[0].distance_to(mid - t * PROBE):
            t = -t
        if t.dot(n2) > MIN_TURN:
            out.append(e)
    return out


def key(e):
    a, m, b = (tuple(round(v, 2) for v in e.position_at(k)) for k in (0, 0.5, 1))
    return (min(a, b), m, max(a, b))


def chains(edges):
    """Edges grouped by shared end points."""
    groups = []
    for e in edges:
        hit = [g for g in groups if any(e.distance_to(k) < PROBE for k in g)]
        groups = [g for g in groups if not any(g is h for h in hit)] + [sum(hit, []) + [e]]
    return groups


def sound(p):
    """True when p splits cleanly in two: some fillets come back "valid" yet spoil every later cut."""
    half = box(-BIG, BIG, -BIG, BIG, p.center().Z, 2 * BIG)
    above, under = p & half, p - half
    if above is None or not under.is_valid:
        return False
    return abs(sum(s.volume for s in above.solids()) + under.volume - p.volume) < SPLIT_TOL * p.volume


def fillet(p, edges, r):
    """p with those edges rounded, or None when the kernel refuses or returns a spoilt solid."""
    try:
        q = p.fillet(r, edges)
    except Exception:  # noqa: BLE001  OCC raises bare errors
        return None
    s = q.solids()
    return s[0] if len(s) == 1 and s[0].is_valid and sound(s[0]) else None


def round_chain(p, edges, r):
    """Round a chain in one go, or in halves when the kernel refuses it whole."""
    q = fillet(p, edges, r)
    if q is not None or len(edges) == 1:
        return q or p
    want = {key(e) for e in edges}
    half = sorted(want)[:len(want) // 2]
    for keys in (set(half), want - set(half)):
        now = [e for e in p.edges() if key(e) in keys]
        if now:
            p = round_chain(p, now, r)
    return p


def soften(p, r_up, r_floor, skip=lambda e: False):
    """Round every inside corner: upright ones first, then the rest with a slightly smaller radius."""
    step = (r_up - r_floor) / 3
    for r, upright in ((r_up, True), (r_floor, False), (r_up - step, True), (r_floor - step, False), (r_up - 2 * step, True)):
        todo = [e for e in concave(p) if not skip(e) and (abs(e.tangent_at(0.5).Z) > 0.95) == upright]
        for group in [{key(e) for e in g} for g in chains(todo)]:
            now = [e for e in p.edges() if key(e) in group]
            if now:
                p = round_chain(p, now, r)
    return p
