"""Runtime Exception parts, one function per made part, in world coordinates at rest (wheels: axle frame)."""
import math

import build123d as bd

from . import params as P

YZ = bd.Plane.YZ


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_y(r, y0, y1, x, z):
    return bd.Pos(x, (y0 + y1) / 2, z) * bd.Rot(90, 0, 0) * bd.Cylinder(r, abs(y1 - y0))


def rod_z(r, z0, z1, x, y):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, z1 - z0)


def side_profile(points, x0, x1):
    """Extrude a (y, z) outline along X."""
    return bd.Pos(x0, 0, 0) * bd.extrude(YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def slab(points, z0, z1):
    """Extrude an (x, y) outline."""
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def mirrored(part):
    return bd.mirror(part, YZ)


def both(part):
    """The part and its mirror image left / right."""
    return part + mirrored(part)


def halves(points):
    """Close a right-half outline (front to rear) with its mirror image."""
    return points + [(-x, y) for x, y in reversed(points)]


def one(shape):
    """The single solid of a boolean result."""
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def inside_corners(solid, axis):
    """Straight concave edges along `axis`: the part fills both sides next to the two faces."""
    owners = {}
    for f in solid.faces():
        for e in f.edges().filter_by(axis):
            m = e @ 0.5
            owners.setdefault((round(m.X, 3), round(m.Y, 3), round(m.Z, 3)), []).append((e, f))
    out = []
    for pair in owners.values():
        if len(pair) == 2:
            e, m = pair[0][0], pair[0][0] @ 0.5
            n = [f.normal_at(m) for _, f in pair]
            if n[0].dot(n[1]) < 0.95:
                d = (n[0] - n[1]).normalized() * 0.03
                if solid.is_inside(m + d) and solid.is_inside(m - d):
                    out.append(e)
    return out


def soften(solid, axis, r=P.BLEND, only=None):
    """Round the inside corners along `axis`; a group that refuses is split until the odd edge is alone."""
    def attempt(solid, mids, r):
        edges = [e for e in solid.edges().filter_by(axis) if any((e @ 0.5 - m).length < 0.02 for m in mids)]
        if not edges:
            return solid
        try:
            new = solid.fillet(r, edges)
            if new.is_valid and len(new.solids()) == 1:
                return new.solids()[0]
        except Exception:  # noqa: BLE001 - the kernel refuses the group
            pass
        if len(mids) == 1:
            return attempt(solid, mids, r / 2) if r > P.BLEND / 3 else solid
        k = len(mids) // 2
        return attempt(attempt(solid, mids[:k], r), mids[k:], r)
    return attempt(solid, [e @ 0.5 for e in inside_corners(solid, axis)] if only is None else only, r)


# ------------------------------------------------------------------------------------------------ slope frame
def slope_plane(depth=0.0):
    """Origin on the plough's top edge, X across, Z down the slope, Y into the robot."""
    o = (0, P.FRONT_Y - P.NY * depth, P.FRONT_Z - P.NZ * depth)
    return bd.Plane(origin=o, x_dir=(1, 0, 0), z_dir=(0, P.SY, P.SZ))


def slope_point(s, depth):
    return P.FRONT_Y + P.SY * s - P.NY * depth, P.FRONT_Z + P.SZ * s - P.NZ * depth


def slope_hole(r, depth0, depth1, x):
    """Bore square to the slope at the front screw line."""
    a, b = slope_point(P.FRONT_SCREW_S, depth0), slope_point(P.FRONT_SCREW_S, depth1)
    mid = (x, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    return bd.Plane(origin=mid, z_dir=(0, P.NY, P.NZ)) * bd.Cylinder(r, depth1 - depth0)


def front_holes(r, depth0, depth1):
    out = None
    for x in P.FRONT_SCREW_X:
        for s in (1, -1):
            h = slope_hole(r, depth0, depth1, s * x)
            out = h if out is None else out + h
    return out


# ------------------------------------------------------------------------------------------------ tub
def tub_plan(inset=0.0):
    """Right half outline: nose, chamfer, side, wheel well, rear."""
    return [(P.NOSE_X, P.NOSE_Y), (P.TUB_HW, P.SHOULDER_Y), (P.TUB_HW, P.WELL_Y), (P.WAIST_HW, P.WELL_Y), (P.WAIST_HW, P.TUB_REAR)]


def cavity_plan():
    w, y1 = P.WALL, P.FRONT_WALL - P.WALL
    return [(P.chamfer_x(y1, w), y1), (P.TUB_HW - w, P.SHOULDER_Y - w / 3), (P.TUB_HW - w, P.WELL_Y + w),
            (P.WAIST_HW - w, P.WELL_Y + w), (P.WAIST_HW - w, P.TUB_REAR + w)]


def boss_z(x, y, z0=P.DECK_Z - P.EPS):
    return rod_z(P.BOSS_R, z0, P.PLATE_Z0, x, y)


def side_clear(gap):
    """Everything on the outer side of the plough's side facet moved in by `gap` (right side)."""
    big = 80.0
    a = math.radians(P.FOLD_DEG)
    pl = slope_plane(P.PLOUGH_T + gap)
    box = bd.Rot(0, 0, math.degrees(a)) * bd.Pos(0, -big / 2, 0) * bd.Box(2 * big, big, 2 * big)
    return pl * bd.Pos(P.FOLD_X, 0, 0) * box


def pocket(at, size, gap=P.FIT):
    """Clearance box round a square bought part, up through the open top."""
    (x, y, z), (l, w, h) = at, size
    return span(x - l / 2 - gap, x + l / 2 + gap, y - w / 2 - gap, y + w / 2 + gap, z - h / 2 - 0.05, P.PLATE_Z0 + 1)


def bought_pockets():
    return [pocket((P.SERVO_X, P.SERVO_Y, P.SERVO_Z), (P.SERVO_H, P.SERVO_CASE, P.SERVO_W)),
            pocket((P.BAT_X, P.BAT_Y, P.BAT_Z), (P.BAT_L, P.BAT_W, P.BAT_H)),
            pocket((P.ESC_X, P.ESC_Y, P.ESC_Z), (P.ESC_L, P.ESC_W, P.ESC_H))]


def tub():
    hull = slab(halves(tub_plan()), P.BELLY_Z, P.PLATE_Z0)
    body = hull - slab(halves(cavity_plan()), P.DECK_Z, P.PLATE_Z0 + 1)
    # open nose ahead of the front wall: floor, two cheeks, a round stiffener on the front edge
    y0 = P.FRONT_WALL
    cx = [(P.chamfer_x(y, P.WALL), y) for y in (P.NOSE_Y + 1, y0)]
    body -= slab(halves(cx), P.DECK_Z, P.PLATE_Z0 + 1)
    body += rod_x(P.WALL, -P.NOSE_X, P.NOSE_X, P.NOSE_Y - P.WALL, P.BELLY_Z + P.WALL)
    # hinge lugs, on the floor and against the front wall
    lug = side_profile([(y0 - 0.5, P.DECK_Z - 0.5), (P.PIVOT_Y + 5.0, P.DECK_Z - 0.5), (P.PIVOT_Y + 3.2, P.PIVOT_Z), (P.PIVOT_Y + 1.5, P.PIVOT_Z + 3.0),
                        (y0 - 0.5, P.PIVOT_Z + 4.0)], P.LUG_X0, P.LUG_X1)
    body += both(lug)
    solid_adds, cuts = [], []
    # plate and cap screws, guard screws
    for x, y in P.PLATE_SCREWS + P.CAP_SCREWS:
        solid_adds.append(both(boss_z(x, y)))
        cuts.append(both(rod_z(P.INSERT_R, P.PLATE_Z0 - P.SCREW_LONG, P.PLATE_Z0 + 1, x, y)))
    gy, gz = P.GUARD_SIDE
    solid_adds.append(both(span(P.TUB_HW - 6.5, P.TUB_HW, gy - P.BOSS_R, P.SHOULDER_Y - 0.5, P.DECK_Z - 0.5, P.PLATE_Z0)))
    cuts.append(both(rod_x(P.INSERT_R, P.TUB_HW - 4.2, P.TUB_HW + 1, gy, gz)))
    gx, gz = P.GUARD_REAR
    solid_adds.append(both(rod_y(P.BOSS_R, P.TUB_REAR + 0.5, P.TUB_REAR + 4.2, gx, gz)))
    solid_adds.append(both(span(gx - P.WALL / 2, gx + P.WALL / 2, P.TUB_REAR + 0.5, P.TUB_REAR + 4.2, P.DECK_Z - 0.5, gz)))
    cuts.append(both(rod_y(P.INSERT_R, P.TUB_REAR - 1, P.TUB_REAR + 3.6, gx, gz)))
    # motor cradle: two saddles and side ribs per gearbox
    y_in, y_out = P.MOTOR_Y0 - P.FIT, P.MOTOR_Y1 + P.FIT
    gb0 = P.MOTOR_X + P.MOTOR_FACE - P.GEARBOX_L
    x1 = P.WAIST_HW - P.WALL + P.EPS
    solid_adds.append(both(span(gb0 + 1.0, gb0 + 2.6, y_in - P.WALL, y_out + P.WALL, P.DECK_Z - 0.5, P.PLATE_Z0)))
    solid_adds.append(both(span(x1 - 1.8, x1, y_in - P.WALL, y_out + P.WALL, P.DECK_Z - 0.5, P.PLATE_Z0)))
    solid_adds.append(both(span(gb0 + 1.0, x1, y_in - P.WALL, y_in, P.PLATE_Z0 - 5.0, P.PLATE_Z0)))
    solid_adds.append(both(span(gb0 + 1.0, x1, y_out, y_out + P.WALL, P.DECK_Z - 0.5, P.PLATE_Z0)))
    cuts.append(both(span(gb0 - 1, x1, y_in, y_out, P.AXLE_Z - P.MOTOR_H / 2 - 0.1, P.PLATE_Z0 + 1)))
    nose = P.NOSE_R + P.FIT
    cuts.append(both(rod_x(nose, x1 - 1, P.WAIST_HW + 1, P.AXLE_Y, P.AXLE_Z)
                     + span(x1 - 1, P.WAIST_HW + 1, P.AXLE_Y - nose, P.AXLE_Y + nose, P.AXLE_Z, P.PLATE_Z0 + 1)))
    # servo: four posts round the two ears, ear recess in the front wall
    ex0, ex1 = P.EAR_X - P.EAR_T / 2 - P.FIT, P.EAR_X + P.EAR_T / 2 + P.FIT
    front, rear = P.SERVO_Y + P.SERVO_L / 2 + P.FIT, P.SERVO_Y - P.SERVO_L / 2 - P.FIT
    case0, case1 = P.SERVO_Y - P.SERVO_CASE / 2 - 0.4, P.SERVO_Y + P.SERVO_CASE / 2 + 0.4
    top = P.SERVO_Z + P.SERVO_W / 2
    for xa, xb in ((ex0 - 1.8, ex0), (ex1, ex1 + 1.8)):
        solid_adds.append(span(xa, xb, rear, case0, P.DECK_Z - 0.5, top))
        solid_adds.append(span(xa, xb, case1, P.FRONT_WALL - 1.0, P.DECK_Z - 0.5, top))
    cuts.append(span(ex0, ex1, case1, front, P.SERVO_Z - P.SERVO_W / 2 - 0.05, P.PLATE_Z0 + 1))
    # battery: two floor rails, side wall and front ribs
    bx0, bx1 = P.BAT_X - P.BAT_L / 2 - P.FIT, P.BAT_X + P.BAT_L / 2 + P.FIT
    by0, by1 = P.BAT_Y - P.BAT_W / 2 - P.FIT, P.BAT_Y + P.BAT_W / 2 + P.FIT
    bz = P.BAT_Z - P.BAT_H / 2
    for x in (bx0 + 5, bx1 - 5):
        solid_adds.append(span(x - 0.8, x + 0.8, by1, P.FRONT_WALL - 1, P.DECK_Z - 0.5, bz + 8))
        solid_adds.append(span(x - 2.0, x + 2.0, by0 - P.WALL, by0, P.DECK_Z - 0.5, bz + 4))
    solid_adds.append(span(bx0 - P.WALL, bx0, by0, P.FRONT_WALL - 1, P.DECK_Z - 0.5, bz + 6))
    solid_adds.append(span(bx1, bx1 + P.WALL, by0, by0 + 7, P.DECK_Z - 0.5, bz + 6))
    # ESC: four corner posts with side lips
    for sx in (1, -1):
        for sy in (1, -1):
            x, y = P.ESC_X + sx * (P.ESC_L / 2 - 2.5), P.ESC_Y + sy * (P.ESC_W / 2 + P.FIT)
            solid_adds.append(span(x - 1.5, x + 1.5, y, y + sy * P.WALL, P.DECK_Z - 0.5, P.ESC_Z + P.ESC_H / 2))
    # switch: pocket in the belly, flange up against its roof, screws from below
    hx, hy = P.SW_FLANGE_L / 2 + P.SW_ROOM, P.SW_FLANGE_W / 2 + P.SW_ROOM
    roof = P.SW_SEAT + P.FLOOR_T
    solid_adds.append(span(P.SW_X - hx - P.WALL, P.SW_X + hx + P.WALL, P.SW_Y - hy - P.WALL, P.SW_Y + hy + P.WALL, P.DECK_Z - 0.5, roof))
    for sx in (1, -1):
        x = P.SW_X + sx * P.SW_HOLE
        solid_adds.append(span(x - 1.9 - (sx < 0), x + 1.9 + (sx > 0), P.SW_Y - 2.9, P.SW_Y + 2.9, P.SW_SEAT, P.SW_SEAT + 4.2))
        cuts.append(rod_z(P.INSERT_R, P.SW_SEAT - 1, P.SW_SEAT + 3.6, x, P.SW_Y))
    cuts.append(span(P.SW_X - hx, P.SW_X + hx, P.SW_Y - hy, P.SW_Y + hy, P.BELLY_Z - 1, P.SW_SEAT))
    bx, by = P.SW_BODY_L / 2 + P.FIT, P.SW_BODY_W / 2 + P.FIT
    cuts.append(span(P.SW_X - bx, P.SW_X + bx, P.SW_Y - by, P.SW_Y + by, P.SW_SEAT - 1, P.SW_SEAT + 6))
    cuts += bought_pockets()
    for a in solid_adds:
        body += a
    body = body & hull + rod_x(P.WALL, -P.NOSE_X, P.NOSE_X, P.NOSE_Y - P.WALL, P.BELLY_Z + P.WALL)
    for c in cuts:
        body -= c
    # room for the lever fin over the front wall, pin bores, plough clearance
    body -= span(P.LEVER_X0 - 0.6, P.LEVER_X1 + 0.6, 24.0, P.FRONT_WALL + 1, P.LEVER_Z - 0.6, P.PLATE_Z0 + 1)
    body -= rod_x(P.PIN_R + 0.02, -P.LUG_X1 - 0.1, P.TUB_HW, P.PIVOT_Y, P.PIVOT_Z)
    body -= both(side_clear(0.4))
    body -= slope_plane(P.PLOUGH_T + 0.4) * bd.Pos(0, -20, 0) * bd.Box(4 * P.BODY_HW, 40, 4 * P.BODY_HW)
    body = one(body)
    boxes = bought_pockets() + [span(P.SW_X - hx, P.SW_X + hx, P.SW_Y - hy, P.SW_Y + hy, 0, 9)]
    boxes += [s * span(gb0, P.WAIST_HW, y_in, y_out, 0, 9) for s in (bd.Pos(0, 0, 0), bd.Pos(-gb0 - P.WAIST_HW, 0, 0))]
    tight = [b.bounding_box() for b in boxes]
    snug = [e @ 0.5 for e in inside_corners(body, bd.Axis.Z)
            if any(b.min.X - 0.1 < (e @ 0.5).X < b.max.X + 0.1 and b.min.Y - 0.1 < (e @ 0.5).Y < b.max.Y + 0.1 for b in tight)]
    rest = [e @ 0.5 for e in inside_corners(body, bd.Axis.Z) if all((e @ 0.5 - m).length > 0.01 for m in snug)]
    return one(soften(soften(body, bd.Axis.Z, P.POCKET_R, snug), bd.Axis.Z, P.BLEND, rest))


# ------------------------------------------------------------------------------------------------ clear plate, caps, guard
def plate():
    """Clear cover: open over the lever slot, the motors and the wheels."""
    f = P.FRONT_WALL - 0.4
    inset = 0.4
    out = halves([(P.chamfer_x(f, inset), f), (P.TUB_HW - 0.2, P.SHOULDER_Y - inset), (P.TUB_HW - 0.2, P.WELL_Y),
                  (P.WAIST_HW, P.WELL_Y), (P.WAIST_HW, P.TUB_REAR)])
    body = slab(out, P.PLATE_Z0, P.PLATE_Z1)
    z0, z1 = P.PLATE_Z0 - 1, P.PLATE_Z1 + 1
    slot = P.RAIL_X0 + 1.0
    body -= span(-slot, slot, P.ESC_Y + P.ESC_W / 2, P.NOSE_Y, z0, z1)
    body -= both(span(P.MOTOR_X + P.MOTOR_BACK - 0.6, P.TUB_HW, P.MOTOR_Y0 - 0.5, P.MOTOR_Y1 + 0.5, z0, z1))
    for x, y in P.PLATE_SCREWS + P.CAP_SCREWS:
        body -= both(rod_z(P.M2_CLEAR / 2, z0, z1, x, y))
    return one(soften(one(body), bd.Axis.Z))


def bat_pad():
    l, w = P.BAT_PAD
    return bd.Pos(P.BAT_X, P.BAT_Y, (P.BAT_Z + P.BAT_H / 2 + 0.1 + P.PLATE_Z0) / 2) * bd.Box(l, w, P.PLATE_Z0 - P.BAT_Z - P.BAT_H / 2 - 0.1)


def cap_r():
    """Printed strap that holds a gearbox down; its two screws also hold the clear plate."""
    z, t = P.PLATE_Z1, P.CAP_T
    top = P.MOTOR_TOP + 0.1
    ya, yb = P.CAP_SCREW_YR - 2.6, P.CAP_SCREW_YF + 2.6
    a, b = P.MOTOR_Y0 - 0.15, P.MOTOR_Y1 + 0.15
    body = side_profile([(ya, z), (a, z), (a, top), (b, top), (b, z), (yb, z), (yb, z + t), (b + t, z + t), (b + t, top + t),
                         (a - t, top + t), (a - t, z + t), (ya, z + t)], P.CAP_X0, P.CAP_X1)
    for x, y in P.CAP_SCREWS:
        body -= rod_z(P.M2_CLEAR / 2, z - 1, z + 5, x, y)
        body -= rod_z(P.M2_HEAD / 2 + 0.2, z + t, z + 6, x, y)
    return one(soften(one(body), bd.Axis.X, 0.5))


def guard():
    """Clear strip bent round the rear: outboard of both wheels and across the back."""
    w, r = P.BODY_HW, 2.0
    y0, y1, t = P.REAR_Y, P.GUARD_Y1, P.GUARD_T
    outer = bd.make_face(bd.FilletPolyline((-w, y1), (-w, y0), (w, y0), (w, y1), radius=r + t, close=False).edges() + [bd.Line((w, y1), (-w, y1))])
    inner = bd.make_face(bd.FilletPolyline((-w + t, y1), (-w + t, y0 + t), (w - t, y0 + t), (w - t, y1), radius=r, close=False).edges()
                         + [bd.Line((w - t, y1), (-w + t, y1))])
    body = bd.Pos(0, 0, P.GUARD_Z0) * bd.extrude(outer - inner, P.GUARD_Z1 - P.GUARD_Z0)
    gy, gz = P.GUARD_SIDE
    body -= both(rod_x(P.M2_CLEAR / 2, w - 3, w + 1, gy, gz))
    gx, gz = P.GUARD_REAR
    body -= both(rod_y(P.M2_CLEAR / 2, y0 - 1, y0 + 2, gx, gz))
    return one(body)


# ------------------------------------------------------------------------------------------------ flipper arm
def arm():
    """Two rails with raised tails, sloped front pads, hinge barrel and the lever fin, one print."""
    pad = P.PLOUGH_T
    a, b = slope_point(0, pad), slope_point(P.PAD_LEN, pad)
    c = slope_point(P.PAD_LEN, pad + P.PAD_T)
    neck = P.FRONT_WALL + P.RUN
    py, pz, r = P.PIVOT_Y, P.PIVOT_Z, P.BARREL_R
    outline = [(P.TAIL_Y, P.RAIL_Z0), (P.TAIL_Y, P.TAIL_TOP), (P.RAIL_KINK, P.RAIL_TOP), (P.RAIL_FRONT, P.RAIL_TOP), a, b, c,
               (py + r, pz), (py, pz), (neck, pz + 1.5), (neck, P.RAIL_Z0)]
    rail = side_profile(outline, P.RAIL_X0, P.RAIL_X1)
    y0, y1 = P.MOTOR_Y0 - 0.9, P.MOTOR_Y1 + 0.9
    rail -= span(0, P.RAIL_X1 + 1, y0, y1, P.RAIL_Z0 - 1, P.MOTOR_TOP + 0.25)
    for y in P.SHEET_ROW_Y:
        rail -= rod_z(P.INSERT_R, P.RAIL_Z0 - 1, P.RAIL_TOP + 1, P.SHEET_ROW_X, y)
    body = both(rail) + rod_x(r, -P.RAIL_X1, P.RAIL_X1, py, pz)
    # web between the pads, in line with them, stiff in torsion
    d0, d1 = slope_point(4.0, pad + 1.2), slope_point(4.0, pad + P.PAD_T)
    e0, e1 = slope_point(P.PAD_LEN, pad + 1.2), slope_point(P.PAD_LEN, pad + P.PAD_T)
    body += side_profile([d0, e0, e1, (py + r, pz), (py - 1, pz), d1], -P.RAIL_X0 - 0.5, P.RAIL_X0 + 0.5)
    # lever fin
    body += side_profile([(P.LEVER_REAR, P.LEVER_Z), (P.LEVER_REAR, P.RAIL_TOP - 1.0), (P.RAIL_FRONT, P.RAIL_TOP - 1.0), d0, (py, pz),
                          (neck, pz + 1.5), (neck, P.LEVER_Z)], P.LEVER_X0 - 0.5, P.LEVER_X1)
    body -= rod_x(P.PIN_R + 0.1, -P.RAIL_X1 - 1, P.RAIL_X1 + 1, py, pz)
    body -= front_holes(P.INSERT_R, 0, pad + P.PAD_T + 0.5)
    return one(soften(one(body), bd.Axis.X))


def hinge_pin():
    return rod_x(P.PIN_R, -P.LUG_X1, P.LUG_X1, P.PIVOT_Y, P.PIVOT_Z)


def horn():
    """Servo horn: hub on the spline, arm with a round end that slides under the lever fin."""
    a = math.radians(P.HORN_REST)
    ty, tz = P.SHAFT_Y - P.HORN_R * math.cos(a), P.SERVO_Z + P.HORN_R * math.sin(a)
    hub = rod_x(P.HORN_HUB_R, P.HORN_X0, P.HORN_X1, P.SHAFT_Y, P.SERVO_Z)
    x0 = P.LEVER_X0
    tip = rod_x(P.HORN_ROLL, x0, P.HORN_X1, ty, tz)
    n = (math.sin(a), math.cos(a))
    w0, w1 = P.HORN_HUB_R - 0.3, P.HORN_ROLL
    web = side_profile([(P.SHAFT_Y + n[0] * w0, P.SERVO_Z + n[1] * w0), (ty + n[0] * w1, tz + n[1] * w1),
                        (ty - n[0] * w1, tz - n[1] * w1), (P.SHAFT_Y - n[0] * w0, P.SERVO_Z - n[1] * w0)], x0, P.HORN_X1)
    return one(hub + tip + web)


# ------------------------------------------------------------------------------------------------ plough, forks, top sheet
def plough_section(t):
    """Region behind the outer (t = 0) or inner (t = thickness) skin, across the slope."""
    a = math.radians(P.FOLD_DEG)
    x = P.FOLD_X - t * math.tan(a / 2)
    far, r = 60.0, P.BEND_R + P.PLOUGH_T - t
    pts = [(-x - far * math.cos(a), t + far * math.sin(a)), (-x, t), (x, t), (x + far * math.cos(a), t + far * math.sin(a))]
    top = bd.FilletPolyline(*pts, radius=r, close=False)
    return bd.make_face(list(top.edges()) + [bd.Line(pts[-1], pts[0])])


def plough():
    """One titanium sheet: centre face and two folded side faces."""
    a = math.radians(P.FOLD_DEG)
    tang = (P.BEND_R + P.PLOUGH_T) * math.tan(a / 2)
    pl, length = slope_plane(), P.PLOUGH_LEN
    sheet = pl * bd.extrude(plough_section(0) - plough_section(P.PLOUGH_T), length)
    # side faces: trimmed square to their own skin
    side = pl * bd.Pos(P.FOLD_X, 0, 0) * bd.Rot(0, 0, P.FOLD_DEG) * bd.Rot(90, 0, 0)     # local x outward, y down the slope
    keep = bd.make_face(bd.Polyline((-1, 0), (P.SIDE_LEN, 0), (P.SIDE_LEN, P.SIDE_EDGE), (tang, length), (-1, length), close=True))
    waste = bd.Pos(60, length / 2) * bd.Rectangle(2 * (60 - tang), 4 * length)
    cut = side * bd.extrude(waste - keep, 6, both=True)
    sheet -= both(cut)
    sheet -= front_holes(P.M2_CLEAR / 2, -1, P.PLOUGH_T + 1)
    return one(sheet)


def fork_r():
    """Clear strip on the same two screws as the plough."""
    body = slope_plane() * span(P.FORK_X0, P.FORK_X1, P.PLOUGH_T - P.FORK_T, P.PLOUGH_T, 0, P.FORK_LEN)
    for x in P.FRONT_SCREW_X:
        body -= slope_hole(P.M2_CLEAR / 2, -3, P.PLOUGH_T + 1, x)
    return one(body)


def top_sheet():
    out = halves([(P.SHEET_FRONT_X, P.SHEET_FRONT_Y), (P.SHEET_WING_X, P.SHEET_WING_Y), (P.SHEET_WING_X, P.SHEET_NOTCH_Y),
                  (P.SHEET_HW, P.SHEET_NOTCH_Y), (P.SHEET_HW, P.SHEET_REAR)])
    body = slab(out, P.RAIL_TOP, P.RAIL_TOP + P.SHEET_T)
    for y in P.SHEET_ROW_Y:
        body -= both(rod_z(P.M2_CLEAR / 2, P.RAIL_TOP - 1, P.RAIL_TOP + 2, P.SHEET_ROW_X, y))
    return one(soften(one(body), bd.Axis.Z))


# ------------------------------------------------------------------------------------------------ wheels (axle frame)
def hub_r():
    """Printed ring hub, web on the motor side, D bore pressed on the shaft."""
    half = P.WHEEL_W / 2
    body = rod_x(P.HUB_R, -half, half) - rod_x(P.HUB_R - P.RIM_T, -half + P.WEB_T, half + 1)
    body += rod_x(P.HUB_BOSS_R, -half, half - 1.0)
    r = P.SHAFT_R + P.BORE_FIT
    body -= rod_x(r, -half - 1, half + 1) & span(-half - 1, half + 1, -r, r, -r, P.FLAT_Z + P.BORE_FIT)
    return one(body)


def tyre():
    half = P.WHEEL_W / 2
    band = rod_x(P.WHEEL_R, -half, half)
    band = band.solids()[0].fillet(0.8, band.edges().filter_by(bd.GeomType.CIRCLE))
    return one(band - rod_x(P.HUB_R, -half - 1, half + 1))


PARTS = {"tub": tub, "plate": plate, "cap_r": cap_r, "cap_l": lambda: one(mirrored(cap_r())), "guard": guard, "bat_pad": bat_pad, "arm": arm,
         "hinge_pin": hinge_pin, "horn": horn, "plough": plough, "fork_r": fork_r, "fork_l": lambda: one(mirrored(fork_r())),
         "top_sheet": top_sheet, "hub_r": hub_r, "hub_l": lambda: one(mirrored(hub_r())), "tyre": tyre}
