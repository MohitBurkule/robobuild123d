"""Whopper BVM parts, one function per made part, in world coordinates at rest (wheels: axle frame).
Right-hand parts are drawn, left-hand ones are their mirror images."""
import math

import build123d as bd
import numpy as np
from scipy.spatial import ConvexHull

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits, in any order."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod(r, a, b):
    """Round bar between two points."""
    a, b = bd.Vector(*a), bd.Vector(*b)
    return bd.extrude(bd.Plane(a, z_dir=b - a) * bd.Circle(r), (b - a).length)


def side(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def plan(points, z0, z1):
    """Extrude an (x, y) outline along Z."""
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def hull(points):
    """Convex solid round a set of points, one planar face per side."""
    pts = np.array(points, float)
    h = ConvexHull(pts)
    sides = {}
    for tri, eq in zip(h.simplices, h.equations):
        sides.setdefault(tuple(np.round(eq, 5)), set()).update(tri)
    faces = []
    for eq, idx in sides.items():
        n, q = np.array(eq[:3]), pts[sorted(idx)]
        c = q.mean(0)
        u = (q[0] - c) / np.linalg.norm(q[0] - c)
        w = np.cross(n, u)
        order = np.argsort(np.arctan2((q - c) @ w, (q - c) @ u))
        faces.append(bd.Face(bd.Wire.make_polygon([tuple(p) for p in q[order]], close=True)))
    return bd.Solid(bd.Shell(faces))


def both(part):
    return part + bd.mirror(part, bd.Plane.YZ)


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def mirrored(fn):
    return lambda: one(bd.mirror(fn(), bd.Plane.YZ))


def concave(solid, eps=0.02):
    """Straight inside edges: walking off the edge into one face goes out in front of the other."""
    pairs, out = {}, []
    for f in solid.faces():
        for e in f.edges():
            pairs.setdefault(hash(e), (e, []))[1].append(f)
    for e, near in pairs.values():
        if len(near) != 2 or e.geom_type != bd.GeomType.LINE:
            continue
        p, t = e @ 0.5, e.tangent_at(0.5)
        n1, n2 = (f.normal_at(p) for f in near)
        if abs(n1.dot(n2)) > 0.85:
            continue
        d = n2.cross(t) * eps
        q = p + d if near[1].distance_to(bd.Vertex(*(p + d))) < eps / 10 else p - d
        if (q - p).dot(n1) > 0:
            out.append(e)
    return out


def blend(part, r=P.BLEND, keep=None):
    """Round every inside edge that takes the radius: upright ones first, then the rest, halving a batch that fails."""
    solid = one(part)

    def attempt(s, edges):
        if not edges:
            return s
        try:
            out = s.fillet(r, edges)
            if out.is_valid and len(out.solids()) == 1 and abs(out.volume - s.volume) < 0.2 * s.volume:
                return out.solids()[0]
        except Exception:  # the kernel refuses this batch
            pass
        if len(edges) == 1:
            return s
        half = len(edges) // 2
        for part_ in (edges[:half], edges[half:]):
            mids = [e @ 0.5 for e in part_]
            live = [e for e in concave(s) if any((e @ 0.5 - m).length < 0.05 for m in mids)]
            s = attempt(s, live)
        return s
    for up in (True, False):
        edges = [e for e in concave(solid) if (abs(e.tangent_at(0.5).Z) > 0.85) == up and (keep is None or keep(e @ 0.5))]
        solid = attempt(solid, edges)
    return solid


# ------------------------------------------------------------------------------------------------ outlines
def bar_outline(x0, inset=0.0):
    """Right half of the bar in plan: straight rear and side, corner cut from side face to ramp."""
    w, r, f = P.BODY_HW - inset, P.REAR_Y + inset, P.FRONT_Y - inset
    slope = (P.LID_FRONT_Y - P.BEVEL_Y) / (P.BODY_HW - P.RAMP_OUT)
    shift = inset * math.hypot(1, slope)
    bevel = P.BEVEL_Y - shift + slope * inset
    return [(x0, r), (w, r), (w, bevel), (w - (f - bevel) / slope, f), (x0, f)]


def ramp_hull():
    """Side ramp: flat strip falling from the lid to the floor tip, with the bevel that widens to the side face."""
    top, low, tip = P.TOP_Z, P.BELLY_Z, P.TIP_Z
    root = [(P.RAMP_IN, P.LID_FRONT_Y), (P.RAMP_OUT, P.LID_FRONT_Y), (P.BODY_HW, P.BEVEL_Y), (P.RAMP_IN, P.BEVEL_Y)]
    end = [(P.RAMP_TIP_IN, P.RAMP_TIP_Y), (P.RAMP_TIP_OUT, P.RAMP_TIP_Y), (P.BODY_HW, P.RAMP_TIP_Y - 2 * P.RUN)]
    return hull([(*p, z) for p in root for z in (low, top)] + [(*p, z) for p in end for z in (tip, tip + P.BLUNT)])


def front_bevel():
    """Material removed over the bar's front edge."""
    drop = P.FRONT_Y - P.LID_FRONT_Y
    pts = [(P.LID_FRONT_Y, P.TOP_Z), (P.FRONT_Y, P.TOP_Z - drop * 1.3), (P.FRONT_Y + P.RUN, P.TOP_Z - drop * 1.3), (P.FRONT_Y + P.RUN, P.TOP_Z)]
    return side(pts, -P.RAMP_IN, P.RAMP_IN)


def arch():
    """The front face sweeping forward into the ramp."""
    x0, x1, y1 = P.ARCH_X0, P.ARCH_X1, P.ARCH_Y1
    a, b = bd.Vector(x0, P.FRONT_Y), bd.Vector(x1, y1)
    curve = bd.TangentArc(a, b, tangent=(1, 0))
    edge = bd.Polyline(b, (P.RAMP_OUT, y1), (P.RAMP_OUT, P.FRONT_Y - P.WALL), (x0, P.FRONT_Y - P.WALL), a)
    return bd.Pos(0, 0, P.BELLY_Z) * bd.extrude(bd.make_face([curve, edge]), P.ARCH_TOP - P.BELLY_Z)


# ------------------------------------------------------------------------------------------------ tub
def post(x0, x1, y0, y1, z1):
    return span(x0, x1, y0, y1, P.DECK_Z - P.EPS, z1)


def lid_bosses():
    return [P.SCREW_REAR_IN, P.SCREW_REAR_OUT, P.SCREW_FRONT, P.HOOK_SCREW_IN]


def pilot(x, y, top, length):
    return rod(P.M2_TAP / 2, (x, y, top - length - P.CHIP_ROOM), (x, y, top + P.EPS))


def side_bay():
    """Right-hand walls: wheel well, motor cradle, battery stop, screw columns."""
    x0, x1 = P.WELL_X0, P.WELL_X1
    rear, front = P.INNER_REAR - P.EPS, P.AXLE_Y + P.WELL_R
    out = post(x0, x1, rear, front + P.WALL, P.LID_Z0) + post(x0, P.INNER_HW + P.EPS, front, front + P.WALL, P.LID_Z0)
    y0, y1 = P.AXLE_Y - P.MOTOR_W / 2 - P.POCKET, P.MOTOR_FRONT
    stop = P.MOTOR_BACK - P.POCKET
    out += post(stop - P.WALL, stop, y0 + P.WALL, P.AXLE_Y, P.DECK_Z + 4.5)
    out += post(P.BAT_X + P.BAT_L / 2 + P.POCKET, x0 + P.EPS, y1, y1 + P.WALL, P.LID_Z0)
    out += span(stop + P.WALL * 3, x0 - P.WALL * 2, P.AXLE_Y - P.WALL, P.AXLE_Y + P.WALL, P.DECK_Z - P.EPS, P.AXLE_Z - P.MOTOR_H / 2 - P.FIT / 2)
    x, y = P.SCREW_REAR_OUT
    out += post(x - P.BOSS_R2, x0 + P.EPS, rear, y0, P.LID_Z0)
    for x, y in (P.SCREW_REAR_IN, P.SCREW_FRONT):
        out += rod(P.BOSS_R2, (x, y, P.DECK_Z - P.EPS), (x, y, P.LID_Z0))
    x, y = P.SCREW_REAR_IN
    out += post(x - P.WALL / 2, x + P.WALL / 2, rear, y, P.LID_Z0)
    y1 = P.BAT_Y + P.BAT_W / 2 + P.POCKET
    x, y = P.HOOK_SCREW_IN
    out += post(x - P.BOSS_R2, x + P.BOSS_R2, y1, P.LOW_FRONT + P.EPS, P.LID_Z0)
    x, z = P.LUG_SCREW
    out += span(x - P.BOSS_R2, x + P.BOSS_R2, y1, P.LOW_FRONT + P.EPS, z - P.BOSS_R2, P.LID_Z0)
    for y in (P.BAT_Y - P.BAT_W / 4, P.BAT_Y + P.BAT_W / 4):  # battery stops on the centre wall; leads pass below
        out += span(P.TOWER_X1 - P.EPS, P.BAT_X - P.BAT_L / 2 - P.POCKET, y - P.RIB, y + P.RIB, P.LOW_TOP, P.LID_Z0)
    out += span(P.BAT_X - P.WALL, P.BAT_X + P.WALL, P.BAT_Y - P.BAT_W / 2 + 1, y1 - P.RUN, P.DECK_Z - P.EPS, P.BAT_Z - P.BAT_H / 2 - P.FIT)
    return out


def tower():
    """Wall beside the arm that rises to the hinge."""
    y, z = P.HINGE_Y, P.HINGE_Z
    r = P.TOWER_TOP - z
    web = [(P.INNER_REAR - P.EPS, P.DECK_Z - P.EPS), (P.INNER_REAR - P.EPS, P.LID_Z0), (P.INNER_REAR + P.RUN, P.LID_Z0),
           (y - r, z), (y, z + r), (y + r, z + r / 2), (P.INNER_FRONT - P.RUN, P.LID_Z0), (P.INNER_FRONT + P.EPS, P.LID_Z0), (P.INNER_FRONT + P.EPS, P.DECK_Z - P.EPS)]
    return side(web, P.TOWER_X0, P.TOWER_X1) + rod(r, (P.TOWER_X0, y, z), (P.TOWER_X1, y, z))


def servo_cradle():
    """A post on each side of each servo ear; the servo drops in from above."""
    ear0, ear1 = P.EAR_X - P.SERVO_EAR_T / 2 - P.POCKET, P.EAR_X + P.SERVO_EAR_T / 2 + P.POCKET
    out = post(P.SERVO_X - 4, P.SERVO_X, P.SERVO_Y - 4, P.SERVO_Y + 4, P.DECK_Z + P.FIT)
    for s in (1, -1):
        y0, y1 = P.SERVO_Y + s * (P.SERVO_CASE / 2 + P.CASE_GAP), P.SERVO_Y + s * (P.SERVO_L / 2 + P.EAR_POST_Y)
        out += post(ear0 - P.EAR_POST_X, ear0, y0, y1, P.SERVO_TOP)
        if s < 0:
            out += post(ear1, ear1 + P.EAR_POST_X, y0, y1, P.SERVO_TOP)
    return out


def esc_shelf():
    """Two end posts with a shelf and a lip; the leads leave past them."""
    out = None
    for s in (1, -1):
        edge = P.ESC_Y + s * P.ESC_W / 2
        a = post(P.ESC_X - 2, P.ESC_X + 2, edge - s * P.WALL, edge + s * P.WALL, P.ESC_Z - P.ESC_H / 2 - P.FIT)
        a += post(P.ESC_X - 2, P.ESC_X + 2, edge + s * P.POCKET, edge + s * P.WALL, P.LID_Z0 - P.GAP)
        out = a if out is None else out + a
    return out


def lug_box(grow=0.0):
    """Key on the back of the fork carrier, sunk in the bar's front face."""
    x, z = P.LUG_SCREW
    return span(x - 3.4 - grow, x + 3.4 + grow, P.FRONT_Y - P.CARRIER_KEY - grow, P.FRONT_Y + P.EPS, z - 4.6 - grow, z - 3.0 + grow)


def outer():
    slab = both(plan(bar_outline(-P.EPS), P.BELLY_Z, P.LID_Z0))
    return slab + (both(ramp_hull()) - span(-99, 99, -99, P.FRONT_Y, 0, P.BELLY_Z))


def ramp_zone(seam=0.0):
    return span(P.ARCH_X0 - seam, P.BODY_HW + 9, P.FRONT_Y - seam, P.RAMP_TIP_Y + 9, 0, P.TOP_Z + 9)


def tub():
    """Printed tub: floor, walls, hinge towers, wheel wells, cradles."""
    over = span(-99, 99, -99, P.FRONT_Y + 9, P.LID_Z0, 99)
    body = outer() - over - both(ramp_zone())
    cavity = plan(bar_outline(-P.EPS, P.WALL), P.DECK_Z, 99) & span(-P.EPS, 99, -99, P.INNER_FRONT, 0, 99)
    body -= both(cavity)
    body -= both(plan(bar_outline(-P.EPS, P.WALL), P.DECK_Z, P.LOW_TOP) & span(P.TOWER_X1, P.ARCH_X0, -99, P.LOW_FRONT, 0, 99))
    body += both(side_bay()) + both(tower()) + servo_cradle() + esc_shelf()
    body -= span(-P.TOWER_X0, P.TOWER_X0, P.INNER_FRONT - P.EPS, 9, P.CENTRE_TOP, 99)
    body += both(rod(P.BOSS_R2, (*P.TAIL_SCREW, P.LOW_TOP - 2), (*P.TAIL_SCREW, P.LID_Z0)) + span(
        P.TAIL_SCREW[0] - P.BOSS_R2, P.TAIL_SCREW[0] + P.BOSS_R2, P.INNER_REAR - P.EPS, P.TAIL_SCREW[1], P.LOW_TOP - 2, P.LID_Z0))
    body -= front_bevel() & span(-99, 99, -99, 99, 0, P.LID_Z0)
    body = blend(body, keep=lambda p: p.Z > P.LOW_TOP or abs(p.X) > P.WELL_X0)
    cut = pilot(*P.TAIL_SCREW, P.LID_Z0, 5.4)
    for x, y in lid_bosses():
        p = pilot(x, y, P.LID_Z0, P.LID_SCREW_L - P.LID_T)
        cut += p
    s = P.SHAFT_SLOT / 2
    cut += span(P.WELL_X0 - P.EPS, P.WELL_X1 + P.EPS, P.AXLE_Y - s, P.AXLE_Y + s, P.AXLE_Z, 99)
    cut += rod(s, (P.WELL_X0 - P.EPS, P.AXLE_Y, P.AXLE_Z), (P.WELL_X1 + P.EPS, P.AXLE_Y, P.AXLE_Z))
    x, z = P.LUG_SCREW
    cut += rod(P.M2_TAP / 2, (x, P.LUG_FACE - 10 - P.CHIP_ROOM, z), (x, P.FRONT_Y + P.EPS, z))
    cut += lug_box(P.FIT)
    cut += rod(P.PIN_R - 0.03, (P.TOWER_X0 - P.EPS, P.HINGE_Y, P.HINGE_Z), (P.TOWER_X1 + P.EPS, P.HINGE_Y, P.HINGE_Z))
    # wire windows through the centre walls, behind the servo; opening under the wheels
    cut += span(P.TOWER_X0 - P.EPS, P.TOWER_X1 + P.EPS, P.INNER_REAR + P.RUN, P.INNER_REAR + 5.0, P.DECK_Z + P.EPS, P.DECK_Z + 6.5)
    cut += span(P.WELL_X1, P.WHEEL_OUT + P.RUN, P.AXLE_Y - P.WELL_R + 1.2, P.AXLE_Y + P.WELL_R - 1.2, 0, P.DECK_Z + P.EPS)
    return one(body - both(cut))


def ramp_r():
    """Side ramp and arch, one print with the tub."""
    body = (ramp_hull() + arch()) & ramp_zone(P.SEAM)
    body -= span(0, 99, -99, P.FRONT_Y, P.ARCH_TOP, 99)
    x, y = P.HOOK_SCREW_OUT
    return one(body - pilot(x, y, P.ARCH_TOP, P.LID_SCREW_L - P.HOOK_T))


def tail():
    """Static cover behind the arm: closes the servo bay from above and behind."""
    x = P.TOWER_X0 - P.FIT
    top = P.TAIL_Z0 + P.TAIL_T
    foot = P.TAIL_SCREW[1] + P.BOSS_R2
    body = side([(P.REAR_Y, P.LID_Z0), (foot, P.LID_Z0), (foot, P.TAIL_Z0), (P.TAIL_Y1, P.TAIL_Z0), (P.TAIL_Y1, top), (P.REAR_Y, top)], -x, x)
    sx, sy = P.TAIL_SCREW
    return one(blend(body) - both(rod(P.M2_CLEAR / 2, (sx, sy, 0), (sx, sy, 99))))


# ------------------------------------------------------------------------------------------------ lids
def lid_plate():
    x0 = P.TOWER_X1 + P.FIT
    pts = bar_outline(x0)
    pts[-2:] = [(P.RAMP_OUT, P.LID_FRONT_Y), (P.RAMP_IN, P.LID_FRONT_Y), (P.RAMP_IN - 1, P.FRONT_Y), (x0, P.FRONT_Y)]
    body = plan(pts, P.LID_Z0, P.TOP_Z)
    # gusset that props the tower, with the slot seen in the photo
    y0, y1, w = P.REAR_Y + P.WALL, P.LID_FRONT_Y - 4 * P.WALL, 4.6
    rise = P.HINGE_Z - P.TOP_Z
    body += hull([(x0, y0 + 1, P.LID_Z0), (x0 + w, y0 + 1, P.LID_Z0), (x0, y1, P.LID_Z0), (x0 + w, y1, P.LID_Z0), (x0, y1, P.TOP_Z),
                  (x0 + w, y0 + 1, P.TOP_Z), (x0 + w, y1, P.TOP_Z), (x0, P.HINGE_Y - 2, P.TOP_Z + rise), (x0, P.HINGE_Y + 2, P.TOP_Z + rise),
                  (x0 + 1.4, P.HINGE_Y - 2, P.TOP_Z + rise), (x0 + 1.4, P.HINGE_Y + 2, P.TOP_Z + rise)])
    body -= span(x0 + 1.3, x0 + 3.2, P.HINGE_Y + 5, y1 - 6, P.TOP_Z, 99)
    # raised truss
    a, b, c, d, e = P.ph(33.1, -22.2), P.ph(48.4, -34.0), P.ph(53.0, -26.5), P.ph(45.8, -18.7), P.ph(36.5, -34.0)
    for p, q in ((a, b), (d, e), (b, c)):
        p, q = bd.Vector(*p), bd.Vector(*q)
        bar = bd.Plane(((p.X + q.X) / 2, (p.Y + q.Y) / 2, P.TOP_Z - 0.4), x_dir=(q - p)) * bd.Rectangle((q - p).length, 1.4)
        body += bd.extrude(bar, 1.0, dir=(0, 0, 1))
    slot = span(P.WELL_X1, P.WHEEL_OUT + P.RUN, P.AXLE_Y - P.WELL_R, P.AXLE_Y + P.WELL_R, 0, 99)
    body -= blend_slot(slot) + front_bevel()
    return blend(body)


def blend_slot(slot):
    """Slot cutter with rounded upright corners."""
    s = slot.solids()[0]
    return s.fillet(P.BLEND_UP, s.edges().filter_by(bd.Axis.Z))


def lid_screw_holes():
    out = None
    for x, y in lid_bosses():
        h = rod(P.M2_CLEAR / 2, (x, y, 0), (x, y, P.TOP_Z + P.EPS))
        out = h if out is None else out + h
    return out


def lid_l():
    return one(bd.mirror(lid_plate() - lid_screw_holes(), bd.Plane.YZ))


def lid_r():
    """Right lid with the raised switch housing at the rear."""
    x, h, y1 = P.SWITCH_X, P.BUMP_HX, P.BUMP_Y1
    r = P.REAR_Y
    bump = [(r, P.TOP_Z - P.EPS), (r, P.BUMP_TOP), (P.SWITCH_Y + P.SW_W / 2 + P.POCKET + P.RIB, P.BUMP_TOP), (y1, P.TOP_Z - P.EPS)]
    body = blend(lid_plate() + side(bump, x - h, x + h))
    lx, ly = P.SW_L / 2 + P.POCKET, P.SW_W / 2 + P.POCKET
    body -= span(x - lx, x + lx, P.SWITCH_Y - ly, P.SWITCH_Y + ly, P.SW_SEAT, 99)
    body -= span(x - P.SW_BODY_L / 2 - P.POCKET, x + P.SW_BODY_L / 2 + P.POCKET, P.SWITCH_Y - ly, P.SWITCH_Y + ly, 0, 99)
    for s in (1, -1):
        body -= rod(P.M2_TAP / 2, (x + s * P.SW_HOLE, P.SWITCH_Y, 0), (x + s * P.SW_HOLE, P.SWITCH_Y, 99))
    return one(body - lid_screw_holes())


# ------------------------------------------------------------------------------------------------ hooks on the front corners
def hook_r():
    """Screwed bracket with a curved horn, on the lid's front corner."""
    (xa, ya), (xb, yb) = P.HOOK_SCREW_IN, P.HOOK_SCREW_OUT
    r = P.HEAD_R + 1.0
    x0, x1, xh = xa - r, P.RAMP_IN + 1.0, P.HOOK_X
    top = P.TOP_Z + P.HOOK_T
    body = plan([(x0, ya - r), (xh + 4, ya - r), (xh + 4, P.FRONT_Y - P.FIT), (x0, P.FRONT_Y - P.FIT)], P.TOP_Z, top)
    low = P.ARCH_TOP + P.HOOK_T
    body += plan([(xh - 2.5, P.FRONT_Y - 1), (x1, P.FRONT_Y - 1), (xb + r, yb), (xb + r, yb + 1.0), (xh, P.FRONT_Y + 2.4)], P.ARCH_TOP, low)
    ty, tz = P.HOOK_TIP
    front = bd.ThreePointArc((P.FRONT_Y + 2.0, low), (P.FRONT_Y + 2.9, 0.55 * low + 0.45 * tz), (ty, tz))
    rest = bd.Polyline(front @ 1, (ty - 2.4, tz), (ya, top), (ya, P.ARCH_TOP), (P.FRONT_Y + 2.0, P.ARCH_TOP), front @ 0)
    horn = bd.Pos(xh - 2.5, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face([front, rest]), 5.0)
    body += horn
    body -= span(-99, 99, -99, P.FRONT_Y, 0, P.TOP_Z) + ramp_hull() + (outer_front_edge())
    body = blend(body)
    body -= rod(P.M2_CLEAR / 2, (xa, ya, 0), (xa, ya, 99)) + rod(P.M2_CLEAR / 2, (xb, yb, 0), (xb, yb, 99))
    body -= rod(P.HEAD_R + 0.3, (xb, yb, low), (xb, yb, 99)) + rod(P.HEAD_R + 0.3, (xa, ya, top), (xa, ya, 99))
    return one(body)


def outer_front_edge():
    """Lid corner the hook sits on, grown by the fit gap."""
    return span(0, 99, -99, P.FRONT_Y, 0, P.TOP_Z)


# ------------------------------------------------------------------------------------------------ fork and its carrier
def fork_r():
    """Metal fork on edge: curved top, worn step near the tip."""
    pts = [bd.Vector(*p) for p in P.FORK_TOP]
    curve = bd.Spline(*pts)
    sy, sz = P.FORK_TOP[-1]
    y0 = pts[0].X
    end = [(sy, sz), (sy, sz - 0.5), (P.FORK_TIP_Y, P.TIP_Z + P.BLUNT), (P.FORK_TIP_Y, P.TIP_Z), (22.0, P.TIP_Z), (y0, 1.6), (y0, pts[0].Y)]
    face = bd.make_face([curve, bd.Polyline(*end)])
    body = bd.Pos(P.FORK_X - P.FORK_T / 2, 0, 0) * bd.extrude(bd.Plane.YZ * face, P.FORK_T)
    step = [e for e in body.edges().filter_by(bd.Axis.X) if abs(e.center().Y - sy) < 0.01 and e.center().Z < sz - 0.2]
    body = body.solids()[0].fillet(0.25, step)
    for y, z in P.FORK_SCREWS:
        body -= rod(P.M2_CLEAR / 2 - 0.1, (0, y, z), (99, y, z))
    return one(body)


def carrier_r():
    """Printed clamp that holds the fork, keyed and screwed to the bar's front face."""
    x, z = P.LUG_SCREW
    fx0, fx1 = P.FORK_X - P.FORK_T / 2, P.FORK_X + P.FORK_T / 2
    ys, y0 = [p[0] for p in P.FORK_SCREWS], P.FORK_TOP[0][0]
    tail = y0 - P.FIT
    cx1 = fx1 + P.CHEEK_OUT
    lug = span(x - 3.4, x + 3.4, P.FRONT_Y, P.LUG_FACE, z - 5.4, z)
    lug += rod(3.4, (x, P.FRONT_Y, z), (x, P.LUG_FACE, z))
    end = ys[-1] + 3.0
    zs = [p[1] for p in P.FORK_SCREWS]

    def cheek(xa, xb):
        return side([(tail - 4, 1.2), (tail - 4, 9.5), (tail, 9.5), (end - 2, zs[1] + 3.0), (end, zs[1] + 1.4), (end, 1.2)], xa, xb)
    arm = hull([(px, py, pz) for px, py, pz in (
        *((a, P.LUG_FACE - 2.5, b) for a in (x - 3.4, x + 3.4) for b in (z - 5.4, z - 1)),
        *((a, tail, b) for a in (fx0 - P.CHEEK_T, cx1) for b in (1.2, 9.5)))])
    arm -= span(0, 99, P.LUG_FACE, P.LUG_FACE + 3, z - 2.4, 99)
    body = lug + arm + cheek(fx0 - P.CHEEK_T, fx0) + cheek(fx1, cx1)
    body = blend(body) + lug_box()
    body -= rod(P.M2_CLEAR / 2, (x, -99, z), (x, P.LUG_FACE + P.EPS, z)) + rod(P.HEAD_R + 0.6, (x, P.LUG_FACE, z), (x, 40, z))
    for y, zz in P.FORK_SCREWS:
        body -= rod(P.M2_CLEAR / 2, (0, y, zz), (fx1, y, zz)) + rod(P.M2_TAP / 2, (fx1 - P.EPS, y, zz), (99, y, zz))
    return one(body)


# ------------------------------------------------------------------------------------------------ arm
def on_plate(x, v, depth=0.0):
    """World point on the chevron plate's front face, `depth` behind it."""
    (uy, uz), (ny, nz) = P.PLATE_UP, P.PLATE_OUT
    return x, P.PLATE_BOT[1] + v * uy - depth * ny, P.PLATE_BOT[2] + v * uz - depth * nz


def arm_hull(inset=0.0):
    """Arm cover: flat top, long side chamfers, front leaning back behind the plate."""
    (yr, zr), (yf, zf) = P.ARM_TOP_R, P.ARM_TOP_F
    i, k = inset, 0.45 * inset
    back = lambda z: P.PLATE_BOT[1] + (z - P.PLATE_BOT[2]) * P.PLATE_UP[0] / P.PLATE_UP[1] - (P.PLATE_T + P.FIT * 0 + i) / P.PLATE_OUT[0]
    low = P.ARM_LOW - (P.RUN if i else 0)
    pts = []
    for s in (1, -1):
        pts += [(s * (P.ARM_TOP_HW - k), yr + i, zr - i), (s * (P.ARM_TOP_HW - k), back(zf - i), zf - i)]
        pts += [(s * (P.ARM_HW - i), yr - 1 + i, P.HINGE_Z - k), (s * (P.ARM_HW - i), back(P.TOP_Z + 3.2), P.TOP_Z + 3.2)]
        pts += [(s * (P.ARM_HW - i), yr - 1 + i, low), (s * (P.ARM_HW - i), back(low), low)]
    return hull(pts)


def tines():
    """Two tapering tines with the scoop between them, and the root block that ties them to the cover."""
    ry, rz = P.TINE_ROOT
    y0 = P.FRONT_Y + 3.4
    prof = [(y0, P.TIP_Z), (y0, rz), (ry, rz), (P.TINE_TIP_Y, P.TIP_Z + P.BLUNT), (P.TINE_TIP_Y, P.TIP_Z)]
    out = both(side(prof, P.TINE_IN, P.TINE_OUT))
    wy, wz = P.WEB_END
    t = 1.8
    web = [(y0, rz - 3), (y0, rz), (ry - 1, rz), (wy, wz), (wy - t, wz - t * 0.3), (ry - 2, rz - 3)]
    out += side(web, -P.TINE_IN - P.EPS, P.TINE_IN + P.EPS)
    root = span(-P.TINE_OUT, P.TINE_OUT, y0, 20, rz - 1, P.ARM_LOW + 1.5)
    behind = hull([on_plate(x, v, d) for x in (-30, 30) for v in (-20, 30) for d in (P.PLATE_T, 30)])
    return out + (root & behind)


def fin():
    """Shark-fin tail behind the arm's chamfer."""
    x, y, z = P.FIN_TIP
    yr, zr = P.ARM_TOP_R
    c = bd.ThreePointArc((yr, zr - 0.3), (0.55 * yr + 0.45 * y, zr - 1.6), (y, z))
    d = bd.ThreePointArc(c @ 1, (0.45 * yr + 0.55 * y, zr - 5.5), (yr + 1, zr - 9.0))
    face = bd.make_face([c, d, bd.Polyline(d @ 1, (yr + 3, zr - 4), c @ 0)])
    return bd.Pos(x - 1.6, 0, 0) * bd.extrude(bd.Plane.YZ * face, 1.6)


def arm():
    """Lifter arm: cover over the servo, hinge ears, striker leg, tines."""
    y, z = P.HINGE_Y, P.HINGE_Z
    cover = arm_hull() - arm_hull(P.ARM_WALL)
    x0, x1 = P.ARM_HW - 3.2, P.ARM_HW
    yr = P.ARM_TOP_R[0]
    r = 3.0
    ear = side([(y, z - r), (yr + 1, z - r), (yr + 1, z), (y, z + r)], x0, x1) & span(0, 99, y, 99, 0, 99)
    ear += rod(r, (x0, y, z), (x1, y, z))
    body = cover + both(ear) + both(fin()) + tines() - plate_sheet(P.FIT)
    leg = span(P.HORN_X0, P.HORN_X1, P.ROLL_Y - 13.0, P.ROLL_Y + 2.0, P.STRIKER_Z, 40) & arm_hull_down()
    body = blend(body + leg)
    for s in (1, -1):
        a, b = on_plate(s * P.PLATE_SCREW_X, P.PLATE_SCREW_V, P.PLATE_T), on_plate(s * P.PLATE_SCREW_X, P.PLATE_SCREW_V, P.PLATE_T + 5.6)
        body += rod(P.BOSS_R2, a, b)
        body -= rod(P.M2_TAP / 2, on_plate(s * P.PLATE_SCREW_X, P.PLATE_SCREW_V, 0), on_plate(s * P.PLATE_SCREW_X, P.PLATE_SCREW_V, 9))
    body -= rod(P.PIN_R + 0.12, (-40, y, z), (40, y, z))
    return one(body)


def arm_hull_down():
    """The cover's volume carried down to the striker."""
    return arm_hull(P.ARM_WALL / 2) + span(0, P.ARM_HW, P.ROLL_Y - 14, P.ROLL_Y + 3, P.STRIKER_Z - 1, P.ARM_LOW + 1)


def plate_sheet(grow=0.0):
    """The plate without its holes; `grow` widens the outline, not the thickness."""
    (xb, _, _), (xt, _, _), v = P.PLATE_BOT, P.PLATE_TOP, P.PLATE_L
    half = [(xb, 0), (xt, v), (P.PLATE_FLAT, v), (P.PLATE_VEE, P.PLATE_VEE_T * v)]
    half[0] = (xb + grow, -grow)
    pts = half + [(-x, h) for x, h in reversed(half)]
    frame = bd.Plane(on_plate(0, 0), x_dir=(-1, 0, 0), z_dir=(0, *P.PLATE_OUT))
    return blend(bd.extrude(frame * bd.make_face(bd.Polyline(*pts, close=True)), -P.PLATE_T))


def plate():
    """Chevron plate on the arm's front."""
    sheet = plate_sheet()
    for s in (1, -1):
        sheet -= rod(P.M2_CLEAR / 2, on_plate(s * P.PLATE_SCREW_X, P.PLATE_SCREW_V, -1), on_plate(s * P.PLATE_SCREW_X, P.PLATE_SCREW_V, 9))
    return one(sheet)


def hinge_pin():
    return one(rod(P.PIN_R, (-P.TOWER_X1, P.HINGE_Y, P.HINGE_Z), (P.TOWER_X1, P.HINGE_Y, P.HINGE_Z)))


def horn():
    """Servo horn with a rounded end that slides under the striker."""
    a, b = (P.SERVO_OUT_Y, P.SERVO_Z), (P.ROLL_Y, P.ROLL_Z)
    t = math.radians(P.HORN_REST)
    n = (-math.sin(t) * P.ROLL_R, math.cos(t) * P.ROLL_R)
    body = rod(P.HORN_HUB_R, (P.HORN_X0, *a), (P.HORN_X1, *a)) + rod(P.ROLL_R, (P.HORN_X0, *b), (P.HORN_X1, *b))
    body += side([(a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1]), (b[0] - n[0], b[1] - n[1]), (a[0] - n[0], a[1] - n[1])], P.HORN_X0, P.HORN_X1)
    return one(body)


# ------------------------------------------------------------------------------------------------ wheels (axle frame)
def hub_r():
    """Printed hub: rim, spokes, boss with a D bore pressed on the shaft."""
    h = P.WHEEL_W / 2
    ring = rod(P.HUB_R, (-h, 0, 0), (h, 0, 0)) - rod(P.HUB_R - P.RIM_T, (-h - 1, 0, 0), (h + 1, 0, 0))
    body = ring + rod(P.BOSS_R, (-h, 0, 0), (h, 0, 0))
    spoke = span(-h + P.RUN, h - P.RUN, -P.SPOKE_W / 2, P.SPOKE_W / 2, 0, P.HUB_R - P.RIM_T / 2)
    for k in range(P.SPOKES):
        body += bd.Rot(360 * k / P.SPOKES, 0, 0) * spoke
    r = P.SHAFT_R + P.BORE_FIT
    return one(body - (rod(r, (-h - 1, 0, 0), (h + 1, 0, 0)) & span(-h - 1, h + 1, -r, r, -r, P.FLAT_Z + P.BORE_FIT)))


def tyre():
    """Ribbed rubber tyre."""
    r1, h = P.WHEEL_D / 2, P.WHEEL_W / 2
    band = rod(r1 - P.RIB_H, (-h, 0, 0), (h, 0, 0))
    w = math.pi * r1 / P.RIB_N
    rib = span(-h, h, -w / 2, w / 2, r1 - 2 * P.RIB_H, r1) & rod(r1, (-h, 0, 0), (h, 0, 0))
    for k in range(P.RIB_N):
        band += bd.Rot(360 * k / P.RIB_N, 0, 0) * rib
    return one(band - rod(P.HUB_R, (-h - 1, 0, 0), (h + 1, 0, 0)))


PARTS = {
    "tub": tub, "tail": tail, "ramp_r": ramp_r, "ramp_l": mirrored(ramp_r), "lid_r": lid_r, "lid_l": lid_l, "hook_r": hook_r, "hook_l": mirrored(hook_r),
    "fork_r": fork_r, "fork_l": mirrored(fork_r), "carrier_r": carrier_r, "carrier_l": mirrored(carrier_r),
    "arm": arm, "plate": plate, "hinge_pin": hinge_pin, "horn": horn, "hub_r": hub_r, "hub_l": mirrored(hub_r), "tyre": tyre,
}
