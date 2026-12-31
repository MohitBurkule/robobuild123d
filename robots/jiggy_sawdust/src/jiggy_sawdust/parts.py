"""Jiggy Sawdust parts but the tub and its lid (chassis.py), one function per made part, in world
coordinates with the blades parked (wheels: axle frame)."""
import math

import build123d as bd

from robot.cad.parts_lib import both, mirror_of as mirrored, one, rod_x, rod_z, side_profile, span, Tyre

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def rod_along(r, start, direction, length):
    return bd.extrude(bd.Plane(start, z_dir=direction) * bd.Circle(r), length)


def concave(solid, eps=P.PROBE):
    """Straight inside edges: the solid fills 270 degrees round them."""
    owner = {}
    for f in solid.faces():
        for e in f.edges():
            key = tuple(round(c, 3) for c in (*(e @ 0.5), *e.bounding_box().size, e.length))
            owner.setdefault(key, (e, []))[1].append(f)
    out = []
    for e, faces in owner.values():
        if len(faces) != 2 or e.geom_type != bd.GeomType.LINE:
            continue
        p = e @ 0.5
        n1, n2 = (f.normal_at(p) for f in faces)
        if abs(n1.dot(n2)) < P.FLAT_COS and solid.is_inside(p + n1 * eps - n2 * eps / 3):
            out.append(e)
    return out


def blend(solid, r=P.BLEND, want=lambda e: True):
    """Fillet the inside edges: all at once where the kernel allows it, else in ever smaller groups."""
    solid = solid.clean().solids()[0]
    todo = [(e @ 0.5, e % 0.5) for e in concave(solid) if want(e)]
    todo.sort(key=lambda q: (round(abs(q[1].Z)), q[0].X, q[0].Y, q[0].Z))

    def find(edges, mid, along):
        near = [e for e in edges if abs((e % 0.5).dot(along)) > 0.99 and (e @ 0.5 - mid).length < 2 * r]
        return min(near, key=lambda e: (e @ 0.5 - mid).length, default=None)

    def run(group):
        nonlocal solid
        edges = solid.edges().filter_by(bd.GeomType.LINE)
        picked = [e for e in (find(edges, *q) for q in group) if e is not None]
        if not picked:
            return
        try:
            new = solid.fillet(r, picked)
            if new.is_valid and len(new.solids()) == 1:
                solid = new.solids()[0]
                return
        except Exception:  # noqa: BLE001 - kernel failure on a crowded corner: split the group
            pass
        if len(group) > 1:
            run(group[:len(group) // 2])
            run(group[len(group) // 2:])

    run(todo)
    return solid


# ------------------------------------------------------------------------------------------------ plough planes
class Slope:
    """Sheet plate leaning back: the outer face runs from `top` down to `low` in (y, z), thickness goes inward."""

    def __init__(self, top, low, t):
        self.top, self.t = top, t
        self.length = math.dist(top, low)
        self.d = ((low[0] - top[0]) / self.length, (low[1] - top[1]) / self.length)   # down the slope
        self.n = (-self.d[1], self.d[0])                                              # outward

    def at(self, x, s, depth=0.0):
        """Point at `x`, `s` down the slope, `depth` under the outer face."""
        return bd.Vector(x, *(self.top[i] + s * self.d[i] - depth * self.n[i] for i in (0, 1)))

    @property
    def normal(self):
        return bd.Vector(0, *self.n)

    def plate(self, outline):
        pts = [self.at(x, self.length if s is None else s) for x, s in outline]
        return bd.extrude(bd.make_face(bd.Polyline(*pts, close=True)), self.t, dir=-self.normal)

    def rib(self, x, half, s0):
        """Rib between the box front and the back of the plate."""
        inner = [self.at(0, s, self.t) for s in (s0, 3 * self.length)]
        body = side_profile([(P.FRONT_Y - P.EPS, P.BELLY_Z), (P.FRONT_Y - P.EPS, inner[0].Z), (inner[0].Y, inner[0].Z),
                             (inner[1].Y, inner[1].Z), (P.FRONT_Y - P.EPS, inner[1].Z)], x - half, x + half)
        (y0, z0), (y1, z1) = ((v.Y, v.Z) for v in inner)
        rim = y0 + (P.BELLY_Z + P.NOSE_EDGE - z0) * (y1 - y0) / (z1 - z0)             # upright end: no feather edge
        return body & span(-P.BODY_HW, P.BODY_HW, P.FRONT_Y - P.EPS, rim, P.BELLY_Z, P.WALL_TOP)


ALU, CLEAR = Slope(P.ALU_TOP, P.ALU_LOW, P.SHEET_T), Slope(P.PC_TOP, P.PC_LOW, P.PC_T)


def nose_points(side):
    r, t, c = (bd.Vector(*p) for p in (P.NOSE_RIDGE, P.NOSE_TIP, P.NOSE_CORNER))
    return r, t, bd.Vector(side * c.X, c.Y, c.Z)


def nose_normal(side):
    r, t, c = nose_points(side)
    n = (t - r).cross(c - r).normalized()
    return n if n.Z > 0 else -n


def nose_screws(side):
    n, ridge = nose_normal(side), nose_points(side)[0]
    flat = [bd.Vector(side * x, y, 0) for x, y in P.NOSE_SCREWS]
    return [p + bd.Vector(0, 0, (ridge - p).dot(n) / n.Z) for p in flat]


def under_nose():
    """Everything below the nose sheet, ahead of the box."""
    depth = P.SHEET_T
    body = span(-P.NOSE_CORNER[0] - P.EPS, P.NOSE_CORNER[0] + P.EPS, P.FRONT_Y - P.EPS, P.NOSE_TIP[1], P.BELLY_Z, P.NOSE_RIDGE[2])
    for side in (1, -1):
        n = nose_normal(side)
        body -= bd.extrude(bd.Plane(bd.Vector(*P.NOSE_RIDGE) - n * depth, z_dir=n) * bd.Rectangle(P.BIG, P.BIG), P.BIG)
    crest = nose_normal(1) + nose_normal(-1)              # flat crest, clear of the sheet's inside bend
    drop = (P.BEND_R + P.SHEET_T) / nose_normal(1).dot(crest.normalized()) - P.BEND_R + P.GAP
    body -= bd.extrude(bd.Plane(bd.Vector(*P.NOSE_RIDGE) - crest.normalized() * drop, z_dir=crest) * bd.Rectangle(P.BIG, P.BIG), P.BIG)
    body &= span(-P.BIG, P.BIG, 0, P.BIG, P.BELLY_Z + P.NOSE_EDGE, P.BIG)
    return body + bd.extrude(body.faces().sort_by(bd.Axis.Z)[0], P.NOSE_EDGE, dir=(0, 0, -1))     # upright rim: no feather edge


# ------------------------------------------------------------------------------------------------ floor plate screws
def hatch_screws():
    return [(s * x, y) for s in (1, -1) for x, y in P.HATCH_SCREWS]


def skid_screws():
    return [(s * x, y) for x, y in P.SKID_SCREWS for s in ((1, -1) if x else (1,))]


def plough_support():
    """Ribs behind both plates and a solid pyramid under the nose."""
    out = None
    for slope, screws in ((ALU, P.ALU_SCREWS), (CLEAR, P.PC_SCREWS)):
        for x, s in screws:
            r = slope.rib(x, P.PLOUGH_BOSS_R, s - P.PLOUGH_BOSS_R - P.RUN)
            out = r if out is None else out + r
    return out + under_nose()


def insert_bore(at, direction):
    """Heat-set insert hole with a rounded floor."""
    bore = rod_along(P.INSERT_R, at, direction, P.NOSE_SCREW_L + P.FIT + P.GAP)
    return bore.solids()[0].fillet(P.RUN, bore.edges().filter_by(bd.GeomType.CIRCLE).sort_by(lambda e: e.arc_center.dot(direction))[-1:])


def plough_pilots():
    out = [rod_along(P.M3_TAP / 2, slope.at(x, s), -slope.normal, P.PLATE_SCREW_L + 2 * P.FIT)
           for slope, screws in ((ALU, P.ALU_SCREWS), (CLEAR, P.PC_SCREWS)) for x, s in screws]
    small = P.SMALL_SCREW_L + 2 * P.FIT
    out += [insert_bore(p, -nose_normal(side)) for side in (1, -1) for p in nose_screws(side)]
    out += [rod_z(P.M2_TAP / 2, P.BELLY_Z - P.EPS, P.BELLY_Z - P.SKID_T + small, x, y) for x, y in skid_screws()]
    out += [rod_z(P.M2_TAP / 2, P.BELLY_Z, P.BELLY_Z + small, x, y) for x, y in hatch_screws()]
    return out


# ------------------------------------------------------------------------------------------------ floor plates
def hatch():
    """Clear floor plate under the motors."""
    body = span(-P.BODY_HW, P.BODY_HW, P.HATCH_Y0, P.HATCH_Y1, P.BELLY_Z, P.BELLY_Z + P.HATCH_T)
    body = body.solids()[0].fillet(P.BLEND + P.FIT, body.edges().filter_by(bd.Axis.Z))
    for x, y in hatch_screws():
        body -= rod_z(P.M2_CLEAR / 2, 0, P.DECK_Z + P.HATCH_T, x, y)
    return one(body)


def skid():
    """1.5 mm steel plate under the nose, countersunk screws."""
    foot = under_nose().faces().sort_by(bd.Axis.Z)[0]
    body = bd.extrude(foot, P.SKID_T, dir=(0, 0, -1)) & span(-P.BIG, P.BIG, P.FRONT_Y + P.RUN, P.BIG, 0, P.BIG)
    for x, y in skid_screws():
        body -= rod_z(P.M2_CLEAR / 2, 0, P.DECK_Z, x, y)
        head = P.BELLY_Z - P.SKID_T
        body -= bd.Pos(x, y, head + P.CSK_K / 2) * bd.Cone(P.CSK_R + P.FIT, P.CSK_R + P.FIT - P.CSK_K, P.CSK_K)
    return one(body)


# ------------------------------------------------------------------------------------------------ plough sheets
def nose():
    """1.5 mm aluminium folded along the ridge; each face is a flat triangle cut square to the sheet."""
    r, t, _ = nose_points(1)
    ridge = (t - r).normalized()
    n = nose_normal(1)
    flat = ridge.cross(n).normalized()
    flat = flat if flat.X > 0 else -flat                 # in the right face, square to the ridge
    up = bd.Vector(1, 0, 0).cross(ridge)
    up = up if up.Z > 0 else -up
    a = math.asin(-flat.dot(up))    # each face falls away from the ridge by this angle
    ro, ri = P.BEND_R + P.SHEET_T, P.BEND_R
    w = 2 * P.NOSE_TIP[1]
    plane = bd.Plane(r - ridge * P.BEND_R * 4, x_dir=(1, 0, 0), z_dir=ridge)
    sy = 1 if plane.y_dir.dot(up) > 0 else -1
    # section: the outer faces meet at the origin when extended; the bend is tangent to both
    drop = ro / math.cos(a)

    def ring(rad):
        c = -drop
        q = (rad * math.sin(a), c + rad * math.cos(a))
        far = (q[0] + w * math.cos(a), q[1] - w * math.sin(a))
        return q, far, (0.0, c + rad)

    (o1, o2, o3), (i1, i2, i3) = ring(ro), ring(ri)
    m = lambda p, s=1: (s * p[0], sy * p[1])  # noqa: E731
    outer = bd.ThreePointArc(m(o1, -1), m(o3), m(o1))
    inner = bd.ThreePointArc(m(i1), m(i3), m(i1, -1))
    rim = [outer, bd.Line(m(o1), m(o2)), bd.Line(m(o2), m(i2)), bd.Line(m(i2), m(i1)), inner,
           bd.Line(m(i1, -1), m(i2, -1)), bd.Line(m(i2, -1), m(o2, -1)), bd.Line(m(o2, -1), m(o1, -1))]
    strip = bd.extrude(plane * bd.make_face(rim), P.NOSE_TIP[1])
    keep, over = None, 4 * P.SHEET_T
    for side in (1, -1):
        p0, p1, p2 = nose_points(side)
        back = (p0 - p2).normalized() * over
        fwd = (p1 - p2).normalized() * over
        face = bd.make_face(bd.Polyline(p0 + back, p1 + fwd, p2, close=True))
        tool = bd.extrude(face, over, both=True)
        tool &= span(0, side * P.BIG, 0, P.BIG, -P.BIG, P.BIG)
        keep = tool if keep is None else keep + tool
    body = strip & keep
    for side in (1, -1):
        for p in nose_screws(side):
            body -= rod_along(P.M2_CLEAR / 2, p + nose_normal(side) * P.SHEET_T, -nose_normal(side), 3 * P.SHEET_T)
    return one(body)


def plate(slope, outline, screws):
    body = slope.plate(outline)
    for x, s in screws:
        body -= rod_along(P.M3_CLEAR / 2, slope.at(x, s, -P.RUN), -slope.normal, slope.t + 2 * P.RUN)
    return one(body)


# ------------------------------------------------------------------------------------------------ yoke and blades (parked)
def swing(part):
    """Turn a part drawn along +Y from the pivot into the parked position."""
    return bd.Pos(0, P.PIVOT_Y, P.PIVOT_Z) * bd.Rot(P.BLADE_PARK, 0, 0) * part


def arm(x0, x1, reach):
    half = P.ARM_W / 2
    return rod_x(P.HUB_YOKE_R, x0, x1) + span(x0, x1, 0, reach, -half, half)


def yoke():
    """Clear printed yoke: two arms for the blades, a cross bar ahead of the servo, a web on the servo output."""
    body = both(arm(P.ARM_X0, P.ARM_X1, P.ARM_R)) + arm(P.WEB_X1 - P.WEB_T, P.WEB_X1, P.BAR_R0 + P.BAR_T)
    body += span(-P.ARM_X0 - P.EPS, P.ARM_X0 + P.EPS, P.BAR_R0, P.BAR_R0 + P.BAR_T, -P.BAR_H / 2, P.BAR_H / 2)
    body = blend(one(body), P.BLEND)
    body += both(rod_x(P.HUB_YOKE_R, P.ARM_X0, P.HUB_X1))
    body -= both(rod_x(P.PIN_R, P.ARM_X0 + P.RUN, P.BODY_HW))
    body -= rod_x(P.SPLINE_R, P.WEB_X1 - P.WEB_T + P.RUN, P.WEB_X1 + P.EPS)            # 4.8 mm spline
    body -= rod_x(P.M2_CLEAR / 2, P.WEB_X1 - 2 * P.WEB_T, P.WEB_X1 + P.EPS)                # its centre screw
    for r in P.BLADE_SCREWS:
        body -= both(rod_x(P.M2_CLEAR / 2, P.ARM_X0 - P.EPS, P.ARM_X1 + P.EPS, r))
    return one(swing(body))


def blade_r():
    """Wood jigsaw blade, 1.2 mm steel: teeth on the lower edge, tip cut at an angle."""
    h = P.BLADE_H / 2
    pts = [(P.BLADE_R0, h), (P.BLADE_LEN, h), (P.BLADE_LEN - P.BLADE_NOSE, -h)]
    n = int((P.BLADE_LEN - P.BLADE_NOSE - P.TEETH_R0) / P.TOOTH_P)
    y = P.BLADE_LEN - P.BLADE_NOSE
    gullets = []
    for _ in range(n):
        gullets.append((y - P.TOOTH_P * P.TOOTH_RAKE, -h + P.TOOTH_D))
        pts += [gullets[-1], (y - P.TOOTH_P, -h)]
        y -= P.TOOTH_P
    pts += [(P.BLADE_R0, -h)]
    body = side_profile(pts, P.BLADE_X0, P.BLADE_X0 + P.BLADE_T)
    inner = [e for e in body.edges().filter_by(bd.Axis.X)
             if any(math.hypot(e.center().Y - a, e.center().Z - b) < P.FIT for a, b in gullets)]
    body = body.solids()[0].fillet(P.GULLET_R, inner)
    for r in P.BLADE_SCREWS:
        body -= rod_x(P.M2_CLEAR / 2, P.BLADE_X0 - P.EPS, P.BLADE_X0 + P.BLADE_T + P.EPS, r)
    return one(swing(body))


def pin_r():
    return one(rod_x(P.PIN_R, P.ARM_X0 + P.RUN, P.BODY_HW, P.PIVOT_Y, P.PIVOT_Z))


# ------------------------------------------------------------------------------------------------ wheels (axle frame, axle on X)
def hub_r():
    """Printed hub: rim, spokes, boss with a D bore pressed on the shaft."""
    half = P.WHEEL_W / 2
    window = bd.Circle(P.HUB_R - P.RIM_T) - bd.Circle(P.BOSS_R)
    for k in range(P.SPOKES):
        window -= bd.Rot(0, 0, 360 * (k + 0.5) / P.SPOKES) * bd.Pos(P.HUB_R / 2, 0) * bd.Rectangle(P.HUB_R, P.SPOKE_W)
    face = bd.Circle(P.HUB_R) - bd.fillet(window.vertices(), P.BLEND)
    body = bd.Pos(-half, 0, 0) * bd.extrude(bd.Plane.YZ * face, P.WHEEL_W)
    r = P.SHAFT_R + P.BORE_FIT
    return one(body - (rod_x(r, -half - P.EPS, half + P.EPS) & span(-half - P.EPS, half + P.EPS, -r, r, -r, P.FLAT_Z + P.BORE_FIT)))


def tyre():
    """Block-tread rubber tyre: two rows of blocks, offset by half a pitch."""
    return Tyre(P.WHEEL_D / 2, P.WHEEL_W, P.HUB_R, rib_h=P.TREAD_H, ribs=P.TREAD_N, rows=2).build()


PARTS = {
    "hatch": hatch, "skid": skid, "nose": nose, "plate_alu": lambda: plate(ALU, P.ALU_OUTLINE, P.ALU_SCREWS),
    "plate_clear": lambda: plate(CLEAR, P.PC_OUTLINE, P.PC_SCREWS), "yoke": yoke, "blade_r": blade_r, "blade_l": mirrored(blade_r),
    "pin_r": pin_r, "pin_l": mirrored(pin_r), "hub_r": hub_r, "hub_l": mirrored(hub_r), "tyre": tyre,
}
