"""Shoveron's made parts, in the robot frame at rest (hubs and tyres on their own axle). One side is modelled and
mirrored across the YZ plane."""
import math

import build123d as bd

from . import params as P
from .shapes import (BIG, EPS, below, both, box, crossing, fillet, height, mirror_x, offset_line, one, rod_x, rod_z, soften, xz, yz)


def soft(p, skip=lambda e: False):
    return soften(one(p), P.R_UP, P.R_FLOOR, skip)


# ------------------------------------------------------------------------------------------- shared surfaces
def shovel_offset(d):
    """Shovel underside line moved d upwards (negative = below)."""
    return offset_line(P.SHOVEL_LINE, -d)


def front_facet(drop=0.0):
    """Half space under the cheek's front facet, `drop` below the skin."""
    (y0, z0), (y1, z1) = P.CHEEK_LINE[1:3]
    return below((P.CHEEK_X0, y0, z0 - drop * math.hypot(1, P.FRONT_DROP)), (P.FRONT_DROP, -(z1 - z0) / (y1 - y0), 1))


def rear_facet(drop=0.0):
    return below((P.CHEEK_X0, 0, P.REAR_TOP - drop * math.hypot(1, P.REAR_DROP)), (P.REAR_DROP, 0, 1))


def skin_z(x, y):
    """Height of the cheek skin at (x, y)."""
    out = x - P.CHEEK_X0
    front = height(P.CHEEK_LINE[1:3], y) - out * P.FRONT_DROP
    return min(front, P.REAR_TOP - out * P.REAR_DROP, height(P.CHEEK_LINE, y))


def cover_seat(x, y):
    """Bearing height of a cover screw head at (x, y): flat, just below the lowest skin round the head."""
    r = P.M2_HEAD_D / 2
    return min(skin_z(x + r, y + s * r) for s in (1, -1)) - P.SEAT_DROP


def post_top(x, y):
    return cover_seat(x, y) - P.SEAT_T


def insert_bore(x, y, z, up=False, tip_room=P.M2_CLEAR / 2):
    """Heat-set bore entering at height z, downwards or upwards, with room for the screw tip."""
    s = 1 if up else -1
    a, b = z - s * EPS, z + s * P.INSERT_L
    tip = b + s * tip_room
    core = rod_z(P.M2_CLEAR / 2, *sorted((b - s * EPS, tip)), x, y)
    return rod_z(P.INSERT_BORE / 2, *sorted((a, b)), x, y) + core


# ----------------------------------------------------------------------------------------------- shovel, arm
def shovel():
    low, top = list(P.SHOVEL_LINE), shovel_offset(P.SHOVEL_T)
    w = P.SHOVEL_W / 2
    p = one(yz(low + top[::-1], -w, w))
    for i in range(1, len(low) - 1):
        a, b, c = low[i - 1:i + 2]
        hollow_on_top = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) < 0
        for q, r in ((low[i], P.BEND_R + P.SHOVEL_T * hollow_on_top), (top[i], P.BEND_R + P.SHOVEL_T * (not hollow_on_top))):
            edge = min(p.edges().filter_by(bd.Axis.X), key=lambda e: math.dist((e.center().Y, e.center().Z), q))
            p = p.fillet(r, [edge])
    lip = p.edges().group_by(bd.Axis.Y)[-1]
    corner_y = max(e.center().Y for e in lip)
    upright = [e for e in p.edges() if e.length < 2 * P.SHOVEL_T and abs(abs(e.center().X) - w) < 1e-3
               and corner_y - e.center().Y < P.SHOVEL_T]
    p = p.fillet(P.LIP_CORNER_R, upright)
    for x, y in clamp_screws():
        p -= rod_z(P.M2_CLEAR / 2, 0, BIG, x, y)
    return one(p)


def clamp_screws():
    y = sum(P.CLAMP_Y) / 2
    return [(s * P.CLAMP_SCREW_X, y) for s in (1, -1)]


def arm_top(y):
    return height(P.SHOVEL_LINE, y)


def clamp_seat():
    """Bearing height of the clamp screw heads."""
    return arm_top(sum(P.CLAMP_Y) / 2) + P.SHOVEL_T + P.CLAMP_H - P.HEAD_SINK - 0.2


def clamp():
    y0, y1 = P.CLAMP_Y
    band = shovel_offset(P.SHOVEL_T)[-2:] + shovel_offset(P.SHOVEL_T + P.CLAMP_H)[-2:][::-1]
    p = yz(band, -P.CLAMP_SCREW_X - P.POST_R, P.CLAMP_SCREW_X + P.POST_R) & box(-BIG, BIG, y0, y1, 0, BIG)
    p = one(p)
    p = p.fillet(1.5, p.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[-1] + p.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[-2])
    for x, y in clamp_screws():
        p -= rod_z(P.M2_CLEAR / 2, 0, BIG, x, y) + rod_z(P.M2_HEAD_D / 2 + 0.3, clamp_seat(), BIG, x, y)
    return one(p)


def _leg(x0, x1):
    """Side leg from the pivot up to the arm's skin."""
    y0, y1 = P.LEG_REAR_Y, P.LEG_FRONT_Y
    r, py, pz = P.LEG_R, P.PIVOT_Y, P.PIVOT_Z
    a = math.radians(45)
    front = (py + r * math.cos(a), pz - r * math.sin(a))
    web = yz([(py - r, pz), front, (y1, arm_top(y1) - P.ARM_T), (y1, arm_top(y1)), (y0, arm_top(y0)), (py - r, pz + r)], x0, x1)
    return web + rod_x(r, x0, x1, py, pz)


def arm():
    under = [(P.ARM_FRONT_Y, 0), (P.ARM_FRONT_Y, BIG), (P.LEG_REAR_Y, BIG), (P.LEG_REAR_Y, 0)]
    keep = yz(under, -BIG, BIG)
    top, skin, rib = P.SHOVEL_LINE, shovel_offset(-P.ARM_T), shovel_offset(-P.ARM_T - P.RIB_H)
    top = [*top[:-1], (P.LEG_REAR_Y - EPS, arm_top(P.LEG_REAR_Y - EPS))]
    skin, rib = ([*k[:-1], (P.LEG_REAR_Y - EPS, height(k[-2:], P.LEG_REAR_Y - EPS))] for k in (skin, rib))
    w = P.ARM_HALF
    p = yz(top + skin[::-1], -w, w) + both(yz(top + rib[::-1], w - P.RIB_W, w))
    wing = yz(top + skin[::-1], P.LEFT_LEG[0], P.LEG_X1) & box(-BIG, BIG, P.LEG_REAR_Y, P.LEG_FRONT_Y, 0, BIG)
    p = (p + wing) & keep
    p += _leg(P.LEG_X0, P.LEG_X1) + _leg(*P.LEFT_LEG)
    for x, y in clamp_screws():
        s = math.copysign(1, x)
        boss = box(*sorted((x - s * P.POST_R, s * w)), y - P.POST_R, y + P.POST_R, arm_top(y) - P.INSERT_L - 1.2, arm_top(y) - 0.4)
        p += boss
    p = soft(p)
    for x, y in clamp_screws():
        p -= insert_bore(x, y, arm_top(y))
    p -= horn_shape(P.FIT) + rod_x(P.M2_CLEAR / 2, P.LEG_X0 - EPS, BIG, P.PIVOT_Y, P.PIVOT_Z)
    p -= rod_x(P.PIN_D / 2 + P.FIT, -BIG, 0, P.PIVOT_Y, P.PIVOT_Z)
    return one(p)


def horn_shape(gap=0.0):
    """Moulded servo horn, its arm pointing along the leg."""
    a = math.atan2(arm_top(P.LEG_FRONT_Y) - P.PIVOT_Z, P.LEG_FRONT_Y - P.PIVOT_Y - P.LEG_R)
    x0, x1 = (P.HORN_X0 - (EPS if gap else 0), P.HORN_X0 + P.HORN_T + gap)
    r, tip = P.HORN_R + gap, P.HORN_R * 0.6 + gap
    bar = rod_x(r, x0, x1) + rod_x(tip, x0, x1, P.HORN_L)
    k = math.asin((r - tip) / P.HORN_L)
    pts = [(r * math.sin(k), r * math.cos(k)), (P.HORN_L + tip * math.sin(k), tip * math.cos(k))]
    bar += yz(pts + [(y, -z) for y, z in pts[::-1]], x0, x1)
    return bd.Pos(0, P.PIVOT_Y, P.PIVOT_Z) * bd.Rot(math.degrees(a), 0, 0) * bar


def horn():
    return one(horn_shape() - rod_x(P.M2_CLEAR / 2, 0, BIG, P.PIVOT_Y, P.PIVOT_Z))


def pivot_pin():
    x = P.LEFT_LEG[0]
    return one(rod_x(P.PIN_D / 2, x - EPS, P.JOURNAL[1], P.PIVOT_Y, P.PIVOT_Z)
               + rod_x(P.PIN_HEAD_D / 2, x - P.PIN_HEAD_T - P.FIT, x - P.FIT, P.PIVOT_Y, P.PIVOT_Z))


# --------------------------------------------------------------------------------------------------- bracket
def bracket():
    z0, z1 = P.DECK_Z, P.DECK_Z + P.DECK_T
    p = box(-P.BRACKET_X, P.BRACKET_X, *P.BRACKET_Y, z0, z1)
    p += box(-P.BRIDGE_X, P.BRIDGE_X, P.BRACKET_Y[1] - EPS, P.BRIDGE_Y1, z0, z1)
    p -= box(P.JOURNAL[1] + P.POST_R, P.EAR_X - P.EAR_BOSS_L - P.POST_R, P.SERVO_Y - P.SERVO_W / 2, P.SERVO_Y + P.SERVO_W / 2, 0, BIG)   # wires pass here
    x1, sy = P.EAR_X, P.SERVO_Y
    reach = P.EAR_HOLE + P.POST_R
    hy, hz = P.SERVO_L / 2 + 2 * P.FIT, P.SERVO_W / 2 + 2 * P.FIT
    top = P.PIVOT_Z + hz + P.RIM_T
    p += box(x1 - P.SERVO_WALL_T, x1, sy - reach, sy + reach, z0, top)
    for s in (1, -1):
        ya, yb = sorted((sy + s * hy, sy + s * reach))
        p += box(x1 - P.EAR_BOSS_L, x1, ya, yb, z0, P.PIVOT_Z + P.POST_R)
    j0, j1 = P.JOURNAL
    r = P.LEG_R
    y0, y1 = P.PIVOT_Y - 2 * r, P.PIVOT_Y + 2 * r
    p += yz([(y0, z0), (y1, z0), (y1, z1), (P.PIVOT_Y + r, P.PIVOT_Z), (P.PIVOT_Y + r / 2, P.PIVOT_Z + r),
             (P.PIVOT_Y - r / 2, P.PIVOT_Z + r), (P.PIVOT_Y - r, P.PIVOT_Z), (y0, z1)], j0, j1)
    p -= box(-BIG, BIG, sy - hy, sy + hy, P.PIVOT_Z - hz, P.PIVOT_Z + hz) & box(P.EAR_X - P.EAR_BOSS_L - EPS, BIG, -BIG, BIG, 0, BIG)
    p = soft(p)
    for x, y in P.BRACKET_SCREWS:
        p -= rod_z(P.M2_CLEAR / 2, 0, BIG, x, y)
    for s in (1, -1):
        p -= rod_x(P.M2_TAP / 2, -BIG, BIG, sy + s * P.EAR_HOLE, P.PIVOT_Z) & box(P.EAR_X - P.EAR_BOSS_L - EPS, BIG, -BIG, BIG, 0, BIG)
    p -= rod_x(P.PIN_D / 2, -BIG, 0, P.PIVOT_Y, P.PIVOT_Z)
    return one(p)


# ----------------------------------------------------------------------------------------------------- cover
def _cheek(inset=0.0):
    """Solid under the +X cheek skin; `inset` moves every skin inwards (the cavity)."""
    line = offset_line(P.CHEEK_LINE, inset) if inset else list(P.CHEEK_LINE)
    rear = line[-1][0] + inset
    if inset:
        line = [crossing(*line[:2], (0, -BIG), (1, -BIG)), *line[1:-1], (rear, height(line[-2:], rear))]
        floor = -BIG
    else:
        floor = line[0][1]
    outline = line + [(rear, floor)]
    x0, x1 = (P.CHEEK_X0 + P.COVER_WALL, BIG) if inset else (P.CHEEK_X0, P.CHEEK_X1)
    return yz(outline, x0, x1) & front_facet(inset) & rear_facet(inset)


def _roof():
    """Channel roof under the arm, its steep front and its rear wall."""
    def line(d):
        pts = shovel_offset(-d)[1:]
        return [crossing(*pts[:2], (0, 0), (1, 0)), *pts[1:]]
    half = P.CHEEK_X0 + P.COVER_WALL / 2
    up, low = line(P.ROOF_D), line(P.ROOF_D + P.ROOF_T)
    keep = box(-half, half, P.ROOF_REAR_Y, 0, P.CHEEK_LINE[0][1], BIG)
    rear = yz([(P.ROOF_REAR_Y, height(up, P.ROOF_REAR_Y)), (P.ROOF_REAR_Y, wall_foot()),
               (P.ROOF_REAR_Y + P.ROOF_T, wall_foot()), (P.ROOF_REAR_Y + P.ROOF_T, height(up, P.ROOF_REAR_Y + P.ROOF_T))], -half, half)
    return (yz(up + low[::-1], -half, half) & keep) + rear, low


def wall_foot():
    """Lower edge of the cover's walls over the bracket."""
    return P.DECK_Z + P.DECK_T + 0.3


def cover():
    p = _cheek() - _cheek(P.COVER_T)
    roof, low = _roof()
    # inner walls end at the roof; only the nose ahead of the chassis runs down to the floor
    nose = P.CHASSIS_FRONT_Y + 2 * P.FIT
    under = yz([(nose, -BIG), (nose, height(low, nose)), *[q for q in low if P.ROOF_REAR_Y < q[0] < nose],
                (P.ROOF_REAR_Y, height(low, P.ROOF_REAR_Y)), (P.ROOF_REAR_Y, wall_foot()), (-BIG, wall_foot()), (-BIG, -BIG)],
               P.CHEEK_X0 - EPS, P.CHEEK_X0 + P.COVER_WALL + EPS)
    p -= under
    relief = box(P.CHEEK_X0 - EPS, P.RELIEF_X, -BIG, P.RELIEF_Y, 0, BIG)
    p += (box(P.CHEEK_X0, P.RELIEF_X + P.COVER_WALL, P.CHEEK_LINE[-1][0], P.RELIEF_Y + P.COVER_WALL, wall_foot(), BIG) & _cheek())
    p -= relief
    p -= box(-BIG, BIG, -BIG, P.CHASSIS_FRONT_Y - P.WALL, -BIG, wall_foot()) & box(P.CHEEK_X0 + P.COVER_WALL, BIG, -BIG, -BIG / 2, -BIG, BIG)
    p -= box(P.BLOCK_X[0] - 2 * P.FIT, BIG, -BIG, 0, -BIG, P.BLOCK_TOP + 2 * P.FIT)       # the fork block stands here
    for x, y in P.COVER_SCREWS:
        seat = cover_seat(x, y)
        boss = box(x - P.POST_R, P.IN_X - P.CORNER_GAP, y - P.POST_R, y + P.POST_R, seat - P.SEAT_T, BIG)
        p += boss & _cheek()
    p = soft(both(p) + roof)
    for x, y in P.COVER_SCREWS:
        p -= both(rod_z(P.M2_CLEAR / 2, 0, BIG, x, y) + rod_z(P.M2_HEAD_D / 2 + 0.3, cover_seat(x, y), BIG, x, y))
    return one(p)


# --------------------------------------------------------------------------------------------------- chassis
def _corbel(x0, y0, y1, top, lip=P.INSERT_L + 2.4):
    """Screw block on the side wall, 45 degrees underneath so it prints without support."""
    x1 = P.HALF_W - P.WALL / 2
    block = xz([(x0, top), (x1, top), (x1, top - lip - (x1 - x0)), (x0, top - lip)], y0, y1)
    return block & front_facet(P.COVER_T) & rear_facet(P.COVER_T)


def _tray(size, y, h):
    """Low rib frame round a flat part on the floor, open at its corners."""
    lx, ly = size[0] / 2 + 0.3, size[1] / 2 + 0.3
    t, z0, z1 = P.TRAY_T, P.FLOOR_Z - P.FLOOR_T / 2, P.FLOOR_Z + h
    gap = 3.0
    a = box(lx, lx + t, y - ly + gap, y + ly - gap, z0, z1)
    b = box(-lx + 2 * gap, lx - 2 * gap, ly, ly + t, z0, z1)
    return both(a) + bd.Pos(0, y, 0) * (b + bd.mirror(b, bd.Plane.XZ))


def _drive_bay():
    """Cradle for one gearmotor: two ribs beside it, two pads below and a stop at its end bell, all clear of each
    other so their rounded feet stay off the motor."""
    y, z = P.REAR_AXLE_Y, P.REAR_AXLE_Z
    hy, t, gap = P.MOTOR_HALF_Y + P.FIT, P.TRAY_T, 2 * P.R_UP
    f = P.FLOOR_Z - P.FLOOR_T / 2
    x0, x1 = P.MOTOR_X - P.MOTOR_HALF_Z, P.IN_X - gap
    rib = box(x0, x1, y + hy, y + hy + t, f, z) + box(x0, x1, y - hy - t, y - hy, f, z)
    pads = [box(x, x + 2 * t, y - hy + gap, y + hy - gap, f, z - P.MOTOR_HALF_Z) for x in (x0, x1 - 2 * t)]
    end = P.MOTOR_X + P.MOTOR_REAR - P.FIT
    return rib + pads + box(end - P.WALL, end, y - hy + t, y + hy - t, f, z + 1.2)


def chassis():
    y0, y1, w = P.REAR_Y, P.CHASSIS_FRONT_Y, P.WALL
    z0, zf = P.BELLY_Z, P.FLOOR_Z
    side = box(P.IN_X, P.HALF_W, y0, y1, z0, BIG) & front_facet() & rear_facet()
    side -= box(0, BIG, -BIG, P.CHEEK_LINE[-1][0], P.REAR_H, BIG)
    half = side + box(0, P.HALF_W, y0, y1, z0, zf)
    half += box(0, P.HALF_W, y0, y0 + w, z0, P.REAR_H)
    half += box(0, P.HALF_W, y1 - w, y1, z0, P.CHASSIS_NOSE_H) + box(P.BLOCK_X[0], P.HALF_W, y1 - w, y1, z0, P.CHASSIS_FRONT_H)
    fx0, fx1 = P.BLOCK_FOOT_X
    foot = box(fx0, fx1, y1 - EPS, P.BLOCK_FOOT_Y1, z0, P.TONGUE_TOP)
    half += foot.fillet(P.R_UP, foot.edges().group_by(bd.Axis.Y)[-1].filter_by(bd.Axis.Z) + foot.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Y)[-1].group_by(bd.Axis.Z)[-1])
    wx, wy = P.WAIST_SCREW
    half += box(P.HALF_W - w, wx, wy - P.POST_R, wy + P.POST_R, z0, P.TONGUE_TOP) + rod_z(P.POST_R, z0, P.TONGUE_TOP, wx, wy)
    half += _drive_bay()
    for x, y in P.COVER_SCREWS:
        half += _corbel(x - P.POST_R, y - P.POST_R, y + P.POST_R, post_top(x, y))
    sx, sy = P.BRACKET_SCREWS[0]
    half += _corbel(sx - P.POST_R, sy - P.POST_R, sy + P.POST_R, P.DECK_Z)
    fx, fz = P.FRONT_AXLE_Y, P.FRONT_AXLE_Z
    half += rod_x(P.NUT_AF / math.sqrt(3) + 1.6, P.NUT_BOSS_X, P.IN_X + EPS, fx, fz)
    p = both(half)
    for x, y in P.BRACKET_SCREWS[2:4]:
        p += rod_z(P.POST_R, z0, P.DECK_Z, x, y)
    sw_y, sw_z = P.SWITCH_YZ
    sl, sh = (v / 2 + P.SLEEVE_T for v in P.SWITCH_SIZE[:2])
    p += _corbel(P.IN_X - P.WALL, sw_y - sl, sw_y + sl, sw_z + sh, 2 * sh)
    p += _tray(P.BATTERY_SIZE, P.BATTERY_Y, P.TRAY_H) + _tray(P.ESC_SIZE, P.ESC_Y, P.TRAY_H)
    p = p - both(box(0, BIG, P.REAR_AXLE_Y - P.SHAFT_D / 2 - 0.4, P.REAR_AXLE_Y + P.SHAFT_D / 2 + 0.4, P.REAR_AXLE_Z, BIG) & box(P.IN_X - EPS, BIG, -BIG, 0, 0, BIG))
    p = soft(p)
    p -= both(rod_x(P.SHAFT_D / 2 + 0.4, P.IN_X - EPS, BIG, P.REAR_AXLE_Y, P.REAR_AXLE_Z))
    cuts = [insert_bore(x, y, post_top(x, y)) for x, y in P.COVER_SCREWS]
    cuts += [rod_x(P.AXLE_D / 2 + 0.2, 0, BIG, fx, fz), nut_pocket()]
    for x, y in (P.BLOCK_SCREW, P.WAIST_SCREW):
        cuts += [rod_z(P.M2_CLEAR / 2, 0, BIG, x, y) & box(0, BIG, -BIG, 0, 0, P.TONGUE_TOP + EPS),
                 rod_z(P.M2_HEAD_D / 2 + 0.3, -BIG, z0 + P.FOOT_SINK, x, y)]
    for c in cuts:
        p -= both(c)
    for x, y in P.BRACKET_SCREWS:
        p -= insert_bore(x, y, P.DECK_Z)
    lx, ly = (v / 2 + P.FIT for v in P.SWITCH_SIZE[:2])
    p -= box(0, BIG, sw_y - lx, sw_y + lx, sw_z - ly, sw_z + ly) & box(P.IN_X - 2 * P.WALL, BIG, -BIG, 0, 0, BIG)
    p -= rod_x(P.M2_CLEAR / 2, P.IN_X - EPS, BIG, P.PIVOT_Y, P.PIVOT_Z)      # driver hole to the horn screw
    return one(p)


def nut_pocket():
    r = (P.NUT_AF / 2 + 0.05) / math.cos(math.pi / 6)
    hexa = bd.extrude(bd.Plane.YZ * bd.RegularPolygon(r, 6, rotation=30), amount=P.HALF_W - P.NUT_WALL)
    return bd.Pos(0, P.FRONT_AXLE_Y, P.FRONT_AXLE_Z) * hexa


# ------------------------------------------------------------------------------------------------------ pods
def _outer_spline():
    return bd.Spline(*P.POD_OUTER)


def _plan(edge, x_in, y0, y1):
    """Face between a plan curve and the line x = x_in."""
    a, b = edge.position_at(0), edge.position_at(1)
    corners = [(b.X, b.Y), (b.X, y1), (x_in, y1), (x_in, y0), (a.X, y0), (a.X, a.Y)]
    corners = [q for i, q in enumerate(corners) if not i or math.dist(q, corners[i - 1]) > 1e-6]
    return bd.make_face([edge, *bd.Polyline(*corners).edges()])


def pod():
    """+X pod: fork block, front wheel shell and the side guard round the rear wheel, one print."""
    z0 = P.BELLY_Z
    outer = _outer_spline()
    n = 24
    inner_pts = []
    for i in range(n + 1):
        q, t = outer.position_at(i / n), outer.tangent_at(i / n)
        inner_pts.append((q.X + P.GUARD_T * t.Y, q.Y - P.GUARD_T * t.X))
    x_in = P.WAIST_X - 2 * P.GUARD_T
    y_end = P.POD_OUTER[-1][1]
    shell = bd.extrude(_plan(outer, x_in, P.POD_OUTER[0][1], y_end), amount=BIG)
    room = bd.extrude(_plan(bd.Spline(*inner_pts), x_in - EPS, inner_pts[0][1], inner_pts[-1][1] - EPS), amount=BIG)
    well_rear = P.FRONT_AXLE_Y - P.FRONT_D / 2 - P.RUN
    shell -= room & box(-BIG, BIG, -BIG, well_rear, -BIG, BIG)
    shell -= box(0, P.SHELL_X, well_rear - EPS, P.BLOCK_REAR_Y, 0, BIG)
    p = shell + box(P.BLOCK_X[0], P.POD_OUTER[0][0] + EPS, P.BLOCK_REAR_Y, 0, 0, BIG)
    p &= yz([(0, z0), *P.POD_TOP_LINE, (P.POD_TOP_LINE[-1][0], z0)], 0, BIG)
    p &= below((0, 0, z0), (0, 1, P.BLOCK_LEAN))
    p = one(p)
    rim = [e for e in p.edges() if e.position_at(0.5).X > 41 and e.position_at(0.5).Y > -26
           and abs(e.position_at(0.5).Z - P.BLOCK_TOP) < 0.1 and e.position_at(0.5).X > 44]
    q = None
    for r in (3.0, 2.0):
        q = q or fillet(p, rim, r)
    p = q or p
    wx, wy = P.WAIST_SCREW
    boss = rod_z(P.POST_R, P.TONGUE_TOP, P.TONGUE_TOP + P.WAIST_BOSS_H, wx, wy)
    p = p - box(0, wx + P.POST_R + P.RUN, wy - P.POST_R - P.FIT, wy + P.POST_R + P.FIT, 0, P.TONGUE_TOP) + boss
    fx0, fx1 = P.BLOCK_FOOT_X
    p -= box(fx0 - P.FIT, fx1 + P.FIT, -BIG, P.BLOCK_FOOT_Y1 + P.FIT, 0, P.TONGUE_TOP)
    p -= box(fx0 - P.CORNER_GAP, fx1 + P.CORNER_GAP, -BIG, P.CHASSIS_FRONT_Y + P.CORNER_GAP, 0, P.TONGUE_TOP + P.CORNER_GAP)
    p = soft(p)
    t = P.FORK_T / 2 + 0.05
    slot = box(P.FORK_X - t, P.FORK_X + t, P.FORK_REAR_Y - 0.1, EPS, 0, P.FORK_TOP[1] + 0.1)
    p -= slot
    y, z = P.FORK_SCREW
    p -= rod_x(P.M2_CLEAR / 2, 0, P.FORK_X, y, z) + rod_x(P.M2_HEAD_D / 2 + 0.3, 0, P.FORK_HEAD_X, y, z)
    p -= rod_x(P.M2_TAP / 2, P.FORK_X, P.FORK_HEAD_X + P.FORK_SCREW_L + EPS, y, z)
    p -= insert_bore(*P.BLOCK_SCREW, P.TONGUE_TOP, True, P.M2_CLEAR) + insert_bore(*P.WAIST_SCREW, P.TONGUE_TOP, True, P.M2_CLEAR)
    ay, az = P.FRONT_AXLE_Y, P.FRONT_AXLE_Z
    p -= rod_x(P.M3_CLEAR / 2, P.SHELL_X - EPS, BIG, ay, az) + rod_x(P.HOLE_D / 2, P.AXLE_HEAD_X, BIG, ay, az)
    a = math.radians(P.HOLE2_DEG)
    p -= bd.Plane(origin=P.HOLE2_AT, z_dir=(math.cos(a), math.sin(a), 0)) * bd.Cylinder(P.HOLE_D / 2, 2 * P.HOLE2_DEPTH)
    return one(p)


def fork():
    """+X fork: aluminium plate on edge."""
    (ty, tz), (fy, fz) = P.FORK_TIP, P.FORK_TOP
    z0 = P.BELLY_Z + P.FIT
    pts = [(ty, tz), (ty, tz + P.FORK_T / 3), (fy, fz), (P.FORK_REAR_Y, fz), (P.FORK_REAR_Y, z0), (0, z0)]
    p = one(yz(pts, P.FORK_X - P.FORK_T / 2, P.FORK_X + P.FORK_T / 2))
    return one(p - rod_x(P.M2_CLEAR / 2, 0, BIG, *P.FORK_SCREW))


# ------------------------------------------------------------------------------------------- wheels and belts
def _turned(profile):
    """Solid of revolution about X from (x, r) points."""
    return bd.revolve(bd.Plane.XY * bd.Polygon(*profile, align=None), bd.Axis.X)


def _pulley(x0, pitch_r, r_in):
    """(x, r) outline of the belt groove, from its inner face x0 to the wheel side."""
    f, g = P.FLANGE_T, P.GROOVE_W
    top, root = pitch_r + P.FLANGE_H, pitch_r - P.BELT_CS / 2
    return [(x0, r_in), (x0, top), (x0 + f, top), (x0 + f, root), (x0 + f + g, root), (x0 + f + g, top), (x0 + 2 * f + g, top)]


PULLEY_X0 = P.BELT_X - P.GROOVE_W / 2 - P.FLANGE_T


def front_hub():
    """+X micro hub on the axle spacer: belt groove inboard, white flange outboard."""
    c, seat = P.FRONT_X, P.FRONT_D / 2 - P.FRONT_TYRE_T
    end = P.FRONT_X0 + P.FRONT_W
    line = [(x - c, r) for x, r in _pulley(PULLEY_X0, P.FRONT_PITCH_R, P.SPACER_D / 2 + P.FIT)]
    out = P.SHELL_X - 0.3 - c
    lip = end - c + 0.05
    line += [(line[-1][0], seat), (lip, seat), (lip, seat + 1.1), (out, seat + 1.1), (out, P.SPACER_D / 2 + P.FIT)]
    return one(_turned(line))


def rear_hub():
    """+X hub pressed on the gearmotor's D shaft: belt groove inboard, dished wheel outboard."""
    c, seat = P.REAR_X, P.REAR_D / 2 - P.REAR_TYRE_T
    h = P.REAR_W / 2
    x0 = PULLEY_X0 - c
    line = [(x, max(r, 0)) for x, r in [(a - c, b) for a, b in _pulley(PULLEY_X0, P.REAR_PITCH_R, 0)]]
    bore_end = P.IN_X - P.FIT + P.SHAFT_L - c + 0.4
    nose = bore_end + 1.2
    rim_in = seat - 1.6
    web = -h + 2.0
    line += [(line[-1][0], seat), (h, seat), (h, rim_in), (web, rim_in), (web, P.HUB_R), (nose, P.HUB_R), (nose, 0)]
    p = one(_turned(line))
    r = P.SHAFT_D / 2 + 0.05
    return one(p - (rod_x(r, x0 - EPS, bore_end) & box(-BIG, BIG, -BIG, BIG, -BIG, P.D_FLAT + 0.05)))


def _tyre(d, w, t):
    p = one(rod_x(d / 2, -w / 2, w / 2) - rod_x(d / 2 - t, -w, w))
    return p.fillet(P.TYRE_EDGE_R, [e for e in p.edges().filter_by(bd.GeomType.CIRCLE) if e.radius > d / 2 - t / 2])


def belt():
    """+X O-ring, stretched round both pulleys."""
    (y1, z1, r1), (y2, z2, r2) = (P.REAR_AXLE_Y, P.REAR_AXLE_Z, P.REAR_PITCH_R), (P.FRONT_AXLE_Y, P.FRONT_AXLE_Z, P.FRONT_PITCH_R)
    d = math.hypot(y2 - y1, z2 - z1)
    base, k = math.atan2(z2 - z1, y2 - y1), math.acos((r1 - r2) / d)

    def at(y, z, r, a):
        return (P.BELT_X, y + r * math.cos(a), z + r * math.sin(a))
    up, dn = base + k, base - k
    a, b = at(y1, z1, r1, up), at(y2, z2, r2, up)
    c, e = at(y2, z2, r2, dn), at(y1, z1, r1, dn)
    path = bd.Wire([bd.Edge.make_line(a, b), bd.Edge.make_three_point_arc(b, at(y2, z2, r2, base), c), bd.Edge.make_line(c, e),
                    bd.Edge.make_three_point_arc(e, at(y1, z1, r1, base + math.pi), a)])
    section = bd.Plane(origin=a, z_dir=bd.Vector(*b) - bd.Vector(*a)) * bd.Circle(P.BELT_CS / 2)
    return one(bd.sweep(section, path=path))


def spacer():
    p = rod_x(P.SPACER_D / 2, P.HALF_W, P.SHELL_X, P.FRONT_AXLE_Y, P.FRONT_AXLE_Z)
    return one(p - rod_x(P.AXLE_D / 2 + 0.1, 0, BIG, P.FRONT_AXLE_Y, P.FRONT_AXLE_Z))


def _sides(name, fn):
    return {f"{name}_r": fn, f"{name}_l": lambda: mirror_x(fn())}


PARTS = {"shovel": shovel, "clamp": clamp, "arm": arm, "horn": horn, "pivot_pin": pivot_pin, "bracket": bracket,
         "cover": cover, "chassis": chassis,
         **_sides("pod", pod), **_sides("fork", fork), **_sides("hub_f", front_hub), **_sides("hub_b", rear_hub),
         **_sides("wheel_f", lambda: _tyre(P.FRONT_D, P.FRONT_W, P.FRONT_TYRE_T)),
         **_sides("wheel_b", lambda: _tyre(P.REAR_D, P.REAR_W, P.REAR_TYRE_T)),
         **_sides("belt", belt), **_sides("spacer", spacer)}
