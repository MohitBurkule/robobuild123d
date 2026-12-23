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


def straight(shape, axis=None):
    return shape.edges().filter_by(axis or bd.GeomType.LINE)


def key(v):
    return tuple(round(c, 3) for c in (v.X, v.Y, v.Z))  # param: organic rounding digits of a position key


def inside_corners(solid, axis=None):
    """Straight concave edges (along `axis`): the part fills both sides next to the two faces."""
    owners = {}
    for f in solid.faces():
        for e in straight(f, axis):
            owners.setdefault(key(e @ 0.5), []).append((e, f))
    out = []
    for pair in owners.values():
        if len(pair) == 2:
            e, m = pair[0][0], pair[0][0] @ 0.5
            n = [f.normal_at(m) for _, f in pair]
            if (n[0] - n[1]).length > P.FIT:
                d = (n[0] - n[1]).normalized() * P.EPS / 2
                if solid.is_inside(m + d) and solid.is_inside(m - d):
                    out.append(e)
    return out


def soften(solid, axis, r=P.BLEND, only=None):
    """Round the inside corners along `axis`; a group that refuses is split until the odd edge is alone."""
    def attempt(solid, mids, r):
        edges = [e for e in straight(solid, axis) if any((e @ 0.5 - m).length < P.EPS for m in mids)]
        if not edges:
            return solid
        try:
            new = solid.fillet(r, edges)
            if new.is_valid and len(new.solids()) == 1:
                return new.solids()[0]
        except Exception:  # noqa: BLE001 - the kernel refuses the group
            pass
        if len(mids) == 1:
            return attempt(solid, mids, r / 2) if r > P.BLEND / 2 else solid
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
def tub_plan():
    """Right half outline: nose, chamfer, side, wheel well, rear."""
    return [(P.NOSE_X, P.NOSE_Y), (P.TUB_HW, P.SHOULDER_Y), (P.TUB_HW, P.WELL_Y), (P.WAIST_HW, P.WELL_Y), (P.WAIST_HW, P.TUB_REAR)]


def hull():
    return slab(halves(tub_plan()), P.BELLY_Z, P.PLATE_Z0)


def cavities():
    """Main bay behind the front wall, open nose bay ahead of it."""
    w, y1 = P.WALL, P.FRONT_WALL - P.WALL
    side = P.TUB_HW - w
    corner = P.SHOULDER_Y + (P.chamfer_x(P.SHOULDER_Y, w) - side) * (P.NOSE_Y - P.SHOULDER_Y) / (P.TUB_HW - P.NOSE_X)
    main = [(P.chamfer_x(y1, w), y1), (side, corner), (side, P.WELL_Y + w), (P.WAIST_HW - w, P.WELL_Y + w), (P.WAIST_HW - w, P.TUB_REAR + w)]
    y2, x2 = P.NOSE_Y - 2 * w, P.NOSE_X - P.NOSE_BLOCK
    nose = [(x2, P.NOSE_Y + 1), (x2, y2), (P.chamfer_x(y2, w), y2), (P.chamfer_x(P.FRONT_WALL, w), P.FRONT_WALL)]
    return slab(halves(main), P.DECK_Z, P.PLATE_Z0 + 1) + slab(halves(nose), P.DECK_Z, P.PLATE_Z0 + 1)


def nose_bead():
    """Round stiffener on the low front edge."""
    return rod_x(P.WALL, -P.NOSE_X, P.NOSE_X, P.NOSE_Y - P.WALL, P.BELLY_Z + P.WALL)


def post(x0, x1, y0, y1, top):
    """Rib or post standing on the floor."""
    return span(x0, x1, y0, y1, P.DECK_Z - P.ROOT, top)


def hinge_lugs():
    """On the floor and against the front wall, one each side of the arm."""
    z0, back, r = P.DECK_Z - P.ROOT, P.FRONT_WALL - P.ROOT, P.BARREL_R
    side = [(back, z0), (P.PIVOT_Y + r + P.WALL, z0), (P.PIVOT_Y + r, P.PIVOT_Z), (P.PIVOT_Y + r / 2, P.PIVOT_Z + r), (back, P.PIVOT_Z + P.LUG_TOP)]
    return both(side_profile(side, P.LUG_X0, P.LUG_X1))


def plate_columns():
    adds, cuts = [], []
    for spots, depth in ((P.PLATE_SCREWS, P.INSERT_BORE), (P.CAP_SCREWS, P.CAP_BORE)):
        for x, y in spots:
            adds.append(both(rod_z(P.BOSS_R, P.DECK_Z - P.ROOT, P.PLATE_Z0, x, y)))
            cuts.append(both(rod_z(P.INSERT_R, P.PLATE_Z0 - depth, P.PLATE_Z0 + 1, x, y)))
    return adds, cuts


def guard_seats():
    """Corner blocks for the side screws, blocks on the rear wall for the rear ones."""
    y, z = P.GUARD_SIDE
    adds = [both(post(P.TUB_HW - P.SIDE_BLOCK, P.TUB_HW, y - P.BOSS_R, P.FRONT_WALL, P.PLATE_Z0) - slab(
        [(0, y + P.BOSS_R + P.WALL), (P.TUB_HW - P.WALL, y + P.BOSS_R + P.WALL), (P.TUB_HW - P.WALL, P.FRONT_WALL + 1), (0, P.FRONT_WALL + 1)], 0, P.PLATE_Z1))]
    cuts = [both(rod_x(P.INSERT_R, P.TUB_HW - P.INSERT_BORE, P.TUB_HW + 1, y, z))]
    x, z = P.GUARD_REAR
    deep = P.TUB_REAR + P.INSERT_BORE
    adds.append(both(post(x - P.BOSS_R, x + P.BOSS_R, P.TUB_REAR + P.ROOT, deep + P.WALL / 2, z + P.BOSS_R)))
    cuts.append(both(rod_y(P.INSERT_R, P.TUB_REAR - 1, deep, x, z)))
    return adds, cuts


def gearbox_zone():
    """(x0, x1, y0, y1) of the clearance box round the right gearbox."""
    x1 = P.MOTOR_X + P.MOTOR_FACE
    return x1 - P.GEARBOX_L - P.CAP_GAP, x1 + P.CAP_GAP, P.MOTOR_Y0 - P.FIT, P.MOTOR_Y1 + P.FIT


def motor_cradles():
    """Close box round each gearbox: two saddles, side ribs, corner stops behind it, shaft slot in the wall."""
    x0, x1, y0, y1 = gearbox_zone()
    w, z0 = P.WALL, P.AXLE_Z - P.MOTOR_H / 2
    adds = [both(post(x0 - w, x0 + w, y0 - w, y1 + w, P.PLATE_Z0)), both(post(x1 - w, x1, y0 - w, y1 + w, P.PLATE_Z0)),
            both(post(x0, x1, y0 - w, y0, P.PLATE_Z0)), both(post(x0, x1, y1, y1 + w, P.PLATE_Z0))]
    can = (P.MOTOR_W / 2 + P.FIT) * math.cos(math.pi / 9)
    shaft = P.NOSE_R + P.FIT
    cuts = [both(span(x0, x1, y0, y1, z0 - P.EPS, P.PLATE_Z0 + 1)),
            both(rod_x(P.MOTOR_W / 2 + P.CAP_GAP, x0 - w - 1, x0 + 1, P.AXLE_Y, P.AXLE_Z)),
            both(span(x0 - w - 1, x0 + 1, P.AXLE_Y - can, P.AXLE_Y + can, P.AXLE_Z, P.PLATE_Z0 + 1)),
            both(rod_x(shaft, x1 - 1, P.WAIST_HW + 1, P.AXLE_Y, P.AXLE_Z)),
            both(span(x1 - 1, P.WAIST_HW + 1, P.AXLE_Y - shaft, P.AXLE_Y + shaft, P.AXLE_Z, P.PLATE_Z0 + 1))]
    return adds, cuts


def servo_posts():
    """Four posts round the two ears, ear recess in the front wall."""
    x0, x1 = P.EAR_X - P.EAR_T / 2 - P.FIT, P.EAR_X + P.EAR_T / 2 + P.FIT
    front, rear = P.SERVO_Y + P.SERVO_L / 2 + P.FIT, P.SERVO_Y - P.SERVO_L / 2 - P.FIT
    case = P.SERVO_CASE / 2 + P.FIT
    top = P.SERVO_Z + P.SERVO_W / 2
    adds = []
    for a, b in ((x0 - P.POST_T, x0), (x1, x1 + P.POST_T)):
        adds += [post(a, b, rear, P.SERVO_Y - case, top), post(a, b, P.SERVO_Y + case, P.FRONT_WALL - 1, top)]
    return adds, [span(x0, x1, P.SERVO_Y + case, front, P.SERVO_Z - P.SERVO_W / 2 - P.EPS, P.PLATE_Z0 + 1)]


def battery_ribs():
    """Left wall up to the plate (nothing sees the pack past it), front and rear stops, right stop."""
    x0, x1 = P.BAT_X - P.BAT_L / 2 - P.FIT, P.BAT_X + P.BAT_L / 2 + P.FIT
    y0, y1 = P.BAT_Y - P.BAT_W / 2 - P.FIT, P.BAT_Y + P.BAT_W / 2 + P.FIT
    w, half = P.WALL, P.BAT_Z
    adds = [post(x0 - w, x0, y0 - w, y1, P.PLATE_Z0), post(x1, x1 + w, y0, y0 + P.BAT_W / 3, half)]
    for x in (x0 + P.BAT_L / 4, x1 - P.BAT_L / 4):
        adds.append(post(x - w / 2, x + w / 2, y1, P.FRONT_WALL - 1, half))
    adds.append(post(x0 - w, x1, y0 - w, y0, half))
    return adds


def esc_posts():
    """Corner posts on all four sides of the board."""
    adds = []
    top = P.AXLE_Z - P.MOTOR_H / 2 - P.CUT_GAP
    for sx in (1, -1):
        for sy in (1, -1):
            x, y = P.ESC_X + sx * (P.ESC_L / 2 + P.FIT), P.ESC_Y + sy * (P.ESC_W / 2 + P.FIT)
            ox, oy = x + sx * P.WALL, y + sy * P.WALL
            adds += [post(x - sx * P.ESC_POST_W, ox, y, oy, top), post(x, ox, y - sy * P.ESC_POST_W, oy, top)]
    return adds


def switch_zone():
    """(x0, x1, y0, y1) of the belly pocket."""
    hx, hy = P.SW_FLANGE_L / 2 + P.SW_ROOM, P.SW_FLANGE_W / 2 + P.SW_ROOM
    return P.SW_X - hx, P.SW_X + hx, P.SW_Y - hy, P.SW_Y + hy


def switch_pocket():
    """Pocket in the belly: flange up against its roof, screws from below."""
    x0, x1, y0, y1 = switch_zone()
    w, z = P.WALL, P.SW_SEAT
    adds = [post(x0 - w, x1 + w, y0 - w, y1 + w, z + P.FLOOR_T)]
    bx, by = P.SW_BODY_L / 2 + P.FIT, P.SW_BODY_W / 2 + P.FIT
    cuts = [span(x0, x1, y0, y1, P.BELLY_Z - 1, z), span(P.SW_X - bx, P.SW_X + bx, y0, P.SW_Y + by, z - 1, z + P.REACH)]
    for sx in (1, -1):
        x = P.SW_X + sx * P.SW_HOLE
        adds.append(span(P.SW_X + sx * bx, x + sx * P.BOSS_R, y0, y1, z, z + P.INSERT_BORE + w / 2))
        cuts.append(rod_z(P.INSERT_R, z - 1, z + P.INSERT_BORE, x, P.SW_Y))
    return adds, cuts


def pocket(at, size, gap=P.FIT):
    """Clearance box round a square bought part, up through the open top."""
    (x, y, z), (l, w, h) = at, size
    return span(x - l / 2 - gap, x + l / 2 + gap, y - w / 2 - gap, y + w / 2 + gap, z - h / 2 - P.EPS, P.PLATE_Z0 + 1)


def bought_pockets():
    return [pocket((P.SERVO_X, P.SERVO_Y, P.SERVO_Z), (P.SERVO_H, P.SERVO_CASE, P.SERVO_W)),
            pocket((P.BAT_X, P.BAT_Y, P.BAT_Z), (P.BAT_L, P.BAT_W, P.BAT_H)),
            pocket((P.ESC_X, P.ESC_Y, P.ESC_Z), (P.ESC_L, P.ESC_W, P.ESC_H))]


def plough_room(gap=P.CUT_GAP):
    """Everything outside the plough's inner skin moved in by `gap`."""
    pl, big = slope_plane(P.PLOUGH_T + gap), P.FAR
    face = bd.Pos(0, -big / 2, 0) * bd.Box(2 * big, big, 2 * big)
    return pl * face + both(pl * bd.Pos(P.FOLD_X, 0, 0) * bd.Rot(0, 0, P.FOLD_DEG) * face)


def fin_window():
    """The lever fin crosses the front wall here."""
    g = P.FIN_WINDOW
    return span(P.LEVER_X0 - g, P.LEVER_X1 + g, P.FRONT_WALL - 2 * P.WALL, P.FRONT_WALL + 1, P.LEVER_Z - g, P.PLATE_Z0 + 1)


def snug_corners(body):
    """Inside corners of the pockets that hold square parts, and all the others."""
    boxes = [b.bounding_box() for b in bought_pockets()]
    zones = [(b.min.X, b.max.X, b.min.Y, b.max.Y) for b in boxes] + [switch_zone()]
    x0, x1, y0, y1 = gearbox_zone()
    zones += [(x0, x1, y0, y1), (-x1, -x0, y0, y1)]
    e, snug, rest = 2 * P.EPS, [], []
    for m in (edge @ 0.5 for edge in inside_corners(body, bd.Axis.Z)):
        inside = any(a - e < m.X < b + e and c - e < m.Y < d + e for a, b, c, d in zones)
        (snug if inside else rest).append(m)
    return snug, rest


def tub():
    skin = hull()
    groups = [plate_columns(), guard_seats(), motor_cradles(), servo_posts(), (battery_ribs() + esc_posts(), bought_pockets()), switch_pocket()]
    body = skin - cavities()
    for adds, _ in groups:
        for a in adds:
            body += a
    body = (body & skin) + nose_bead() + hinge_lugs()
    for _, cuts in groups:
        for c in cuts:
            body -= c
    body -= rod_x(P.PIN_R + P.EPS / 2, -P.LUG_X1 - P.EPS, P.TUB_HW, P.PIVOT_Y, P.PIVOT_Z)
    body = one(body - fin_window() - plough_room())
    snug, rest = snug_corners(body)
    return one(soften(soften(body, bd.Axis.Z, P.POCKET_R, snug), bd.Axis.Z, P.BLEND, rest))


# ------------------------------------------------------------------------------------------------ clear plate, caps, guard
def plate():
    """Clear cover: open over the lever slot, the motors and the wheels."""
    inset = P.CUT_GAP
    f = P.FRONT_WALL - inset
    out = halves([(P.chamfer_x(f, inset), f), (P.TUB_HW - P.FIT, P.SHOULDER_Y - inset), (P.TUB_HW - P.FIT, P.WELL_Y),
                  (P.WAIST_HW, P.WELL_Y), (P.WAIST_HW, P.TUB_REAR)])
    body = slab(out, P.PLATE_Z0, P.PLATE_Z1)
    z0, z1 = P.PLATE_Z0 - 1, P.PLATE_Z1 + 1
    slot = P.RAIL_X0 + 1.0
    body -= span(-slot, slot, P.ESC_Y + P.ESC_W / 2, P.NOSE_Y, z0, z1)
    body -= both(span(P.MOTOR_X + P.MOTOR_BACK - P.CUT_GAP, P.TUB_HW, P.MOTOR_Y0 - P.CUT_GAP, P.MOTOR_Y1 + P.CUT_GAP, z0, z1))
    for x, y in P.PLATE_SCREWS + P.CAP_SCREWS:
        body -= both(rod_z(P.M2_CLEAR / 2, z0, z1, x, y))
    return one(soften(one(body), bd.Axis.Z))


def hold_down(x, y, size, below):
    """Soft block between a part's top face and the plate."""
    z0, z1 = below + P.EPS, P.PLATE_Z0
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Box(*size, z1 - z0)


def bat_pad():
    return hold_down(P.BAT_X, P.BAT_Y, P.BAT_PAD, P.BAT_Z + P.BAT_H / 2)


def esc_pad():
    return hold_down(P.ESC_X, P.ESC_PAD_Y, P.ESC_PAD, P.ESC_Z + P.ESC_H / 2)


def cap_r():
    """Printed strap that holds a gearbox down; its two screws also hold the clear plate."""
    z, t = P.PLATE_Z1, P.CAP_T
    top, half = P.MOTOR_TOP + P.CAP_GAP, P.MOTOR_W / 2 + P.CAP_GAP
    ya, yb = P.CAP_SCREW_YR - P.CAP_EAR, P.CAP_SCREW_YF + P.CAP_EAR
    a, b = P.AXLE_Y - half, P.AXLE_Y + half
    body = side_profile([(ya, z), (a, z), (a, top), (b, top), (b, z), (yb, z), (yb, z + t), (b + t, z + t), (b + t, top + t),
                         (a - t, top + t), (a - t, z + t), (ya, z + t)], P.CAP_X0, P.CAP_X1)
    for x, y in P.CAP_SCREWS:
        body -= rod_z(P.M2_CLEAR / 2, z - 1, z + P.REACH, x, y)
        body -= rod_z(P.M2_HEAD / 2 + P.FIT, z + t, z + P.REACH, x, y)
    # round reliefs: the gearbox corners stay clear and the strap has no notch
    diag = P.BLEND * math.sqrt(0.5)
    for y, s in ((a, 1), (b, -1)):
        body -= rod_x(P.BLEND, P.CAP_X0 - 1, P.CAP_X1 + 1, y + s * diag, top - diag)
    outer = [e @ 0.5 for e in inside_corners(one(body), bd.Axis.X) if (e @ 0.5).Z < top]
    return one(soften(one(body), bd.Axis.X, P.BLEND, outer))


def guard():
    """Clear strip bent round the rear: outboard of both wheels and across the back."""
    w, r = P.BODY_HW, P.GUARD_BEND
    y0, y1, t = P.REAR_Y, P.GUARD_Y1, P.GUARD_T
    outer = bd.make_face(bd.FilletPolyline((-w, y1), (-w, y0), (w, y0), (w, y1), radius=r + t, close=False).edges() + [bd.Line((w, y1), (-w, y1))])
    inner = bd.make_face(bd.FilletPolyline((-w + t, y1), (-w + t, y0 + t), (w - t, y0 + t), (w - t, y1), radius=r, close=False).edges()
                         + [bd.Line((w - t, y1), (-w + t, y1))])
    body = bd.Pos(0, 0, P.GUARD_Z0) * bd.extrude(outer - inner, P.GUARD_Z1 - P.GUARD_Z0)
    gy, gz = P.GUARD_SIDE
    body -= both(rod_x(P.M2_CLEAR / 2, w - 2 * t, w + 1, gy, gz))
    gx, gz = P.GUARD_REAR
    body -= both(rod_y(P.M2_CLEAR / 2, y0 - 1, y0 + 2, gx, gz))
    return one(body)


# ------------------------------------------------------------------------------------------------ flipper arm
def arm():
    """Two rails with raised tails, sloped front pads, hinge barrel and the lever fin, one print."""
    top = P.PLOUGH_T
    low = top + P.PAD_T
    a, b, c = slope_point(0, top), slope_point(P.PAD_LEN, top), slope_point(P.PAD_LEN, low)
    neck, waist = P.FRONT_WALL + P.RUN, P.PIVOT_Z + P.BARREL_R / 2
    py, pz, r = P.PIVOT_Y, P.PIVOT_Z, P.BARREL_R
    outline = [(P.TAIL_Y, P.RAIL_Z0), (P.TAIL_Y, P.TAIL_TOP), (P.TAIL_Y + P.TAIL_FLAT, P.TAIL_TOP), (P.RAIL_KINK, P.RAIL_TOP),
               (P.RAIL_FRONT, P.RAIL_TOP), a, b, c, (py + r, pz), (py, pz), (neck, waist), (neck, P.RAIL_Z0)]
    rail = side_profile(outline, P.RAIL_X0, P.RAIL_X1)
    rail -= span(0, P.RAIL_X1 + 1, P.MOTOR_Y0 - P.RUN, P.MOTOR_Y1 + P.RUN, P.PLATE_Z0, P.MOTOR_TOP + P.FIT)
    for y in P.SHEET_ROW_Y:
        rail -= rod_z(P.INSERT_R, P.RAIL_Z0 - 1, P.RAIL_TOP + 1, P.SHEET_ROW_X, y)
    d0, d1 = slope_point(P.WEB_S, top), slope_point(P.WEB_S, low)
    web = side_profile([d0, b, c, (py + r, pz), (py, pz), (neck, waist), d1], -P.RAIL_X0 - P.ROOT, P.RAIL_X0 + P.ROOT)
    fin = side_profile([(P.LEVER_REAR, P.LEVER_Z), (P.LEVER_REAR, P.FIN_TOP), (P.RAIL_FRONT, P.FIN_TOP), d0, (py, pz), (neck, waist),
                        (neck, P.LEVER_Z)], P.LEVER_X0 - P.ROOT, P.LEVER_X1)
    body = both(rail) + web + fin + rod_x(r, -P.RAIL_X1, P.RAIL_X1, py, pz)
    body = one(body - rod_x(P.PIN_R + P.EPS, -P.RAIL_X1 - 1, P.RAIL_X1 + 1, py, pz))
    for axis in (bd.Axis.X, None):
        body = soften(body, axis)
    return one(body - front_holes(P.INSERT_R, 0, low + P.ROOT))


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
    w0, w1 = P.HORN_HUB_R - P.FIT, P.HORN_ROLL
    web = side_profile([(P.SHAFT_Y + n[0] * w0, P.SERVO_Z + n[1] * w0), (ty + n[0] * w1, tz + n[1] * w1),
                        (ty - n[0] * w1, tz - n[1] * w1), (P.SHAFT_Y - n[0] * w0, P.SERVO_Z - n[1] * w0)], x0, P.HORN_X1)
    return one(hub + tip + web)


# ------------------------------------------------------------------------------------------------ plough, forks, top sheet
def plough_section(t):
    """Region behind the outer (t = 0) or inner (t = thickness) skin, across the slope."""
    a = math.radians(P.FOLD_DEG)
    x = P.FOLD_X - t * math.tan(a / 2)
    far, r = P.FAR, P.BEND_R + P.PLOUGH_T - t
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
    waste = bd.Pos(tang + P.FAR / 2, length / 2) * bd.Rectangle(P.FAR, 2 * P.FAR)
    cut = side * bd.extrude(waste - keep, P.REACH, both=True)
    sheet -= both(cut)
    sheet -= front_holes(P.M2_CLEAR / 2, -1, P.PLOUGH_T + 1)
    return one(sheet)


def fork_r():
    """Clear strip on the same two screws as the plough."""
    body = slope_plane() * span(P.FORK_X0, P.FORK_X1, P.PLOUGH_T - P.FORK_T, P.PLOUGH_T, 0, P.FORK_LEN)
    for x in P.FRONT_SCREW_X:
        body -= slope_hole(P.M2_CLEAR / 2, -P.FORK_T, P.PLOUGH_T + 1, x)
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
    band = band.solids()[0].fillet(P.TYRE_EDGE, band.edges().filter_by(bd.GeomType.CIRCLE))
    return one(band - rod_x(P.HUB_R, -half - 1, half + 1))


PARTS = {"tub": tub, "plate": plate, "cap_r": cap_r, "cap_l": lambda: one(mirrored(cap_r())), "guard": guard, "bat_pad": bat_pad, "esc_pad": esc_pad, "arm": arm,
         "hinge_pin": hinge_pin, "horn": horn, "plough": plough, "fork_r": fork_r, "fork_l": lambda: one(mirrored(fork_r())),
         "top_sheet": top_sheet, "hub_r": hub_r, "hub_l": lambda: one(mirrored(hub_r())), "tyre": tyre}
