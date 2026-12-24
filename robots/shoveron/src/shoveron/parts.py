"""Shoveron's made parts, in the robot frame at rest (hubs and tyres on their own axle). One side is modelled and
mirrored across the YZ plane."""
import math

import build123d as bd

from robot.cad.chassis import Bracket, Chassis, Lid, MotorSeat, Plan, Post, Rails, Shell, Stop

from . import params as P
from .shapes import (BIG, C, EPS, LO, below, both, box, crossing, cut, fillet, height, mirror_x, offset_line, one, rod_x, rod_z, soften, xz, yz)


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


def ceiling():
    """Level underside of the cover behind its slope: roof, cheeks and rear screw seats share it, so no thin steps."""
    return shovel_offset(-P.ROOF_D - P.ROOF_T)[-2][1] - P.ROOF_LEVEL


def cover_seat(x, y):
    """Bearing height of a cover screw head at (x, y): flat, just below the lowest skin round the head."""
    if y == P.COVER_SCREWS[-1][1]:
        return ceiling() + P.SEAT_T
    r = P.M2_HEAD_D / 2
    return min(skin_z(x + r, y + s * r) for s in (1, -1)) - P.SEAT_DROP


def post_top(x, y):
    return cover_seat(x, y) - P.SEAT_T


def insert_bore(x, y, z, up=False, tip_room=0.3):
    """Heat-set bore with a rounded floor, entering at height z, downwards or upwards, with room for the screw tip."""
    r, depth = P.INSERT_BORE / 2, P.INSERT_L + tip_room + 1
    return bd.Pos(x, y, z) * bd.Rot(180 * (not up), 0, 0) * bd.Pos(0, 0, depth) * bd.Rot(180, 0, 0) * counterbore(r, depth + EPS)


def counterbore(r, depth, x=0.0, y=0.0):
    """Screw head pocket along +Z from its floor at z = 0, the floor's edge rounded so it does not notch the print."""
    p = rod_z(r, 0, depth, x, y)
    return p.fillet(P.R_FLOOR, p.edges().group_by(bd.Axis.Z)[0])


HEAD_POCKET_R = P.M2_HEAD_D / 2 + P.R_FLOOR + 0.05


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
    return arm_top(sum(P.CLAMP_Y) / 2) + P.SHOVEL_T + P.CLAMP_H


def clamp():
    y0, y1 = P.CLAMP_Y
    half = P.CLAMP_SCREW_X + P.POST_R
    band = shovel_offset(P.SHOVEL_T)[-2:] + shovel_offset(P.SHOVEL_T + P.CLAMP_H)[-2:][::-1]
    p = yz(band, -half, half) & box(-BIG, BIG, y0, y1, 0, BIG)
    p = one(p)
    p = p.fillet(1.5, p.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[-1] + p.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[-2])
    for x, y in clamp_screws():
        p -= rod_z(P.M2_CLEAR / 2, 0, BIG, x, y)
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
    under = [(0, 0), (0, BIG), (P.LEG_REAR_Y, BIG), (P.LEG_REAR_Y, 0)]
    (ya, za), (yb, zb) = P.SHOVEL_LINE[1:3]
    keep = yz(under, -BIG, BIG) & below((0, P.ARM_FRONT_Y, arm_top(P.ARM_FRONT_Y)), (0, ya - yb, za - zb))       # front end square to the skin
    top, skin, rib = P.SHOVEL_LINE, shovel_offset(-P.ARM_T), shovel_offset(-P.ARM_T - P.RIB_H)
    top = [*top[:-1], (P.LEG_REAR_Y - EPS, arm_top(P.LEG_REAR_Y - EPS))]
    skin, rib = ([*k[:-1], (P.LEG_REAR_Y - EPS, height(k[-2:], P.LEG_REAR_Y - EPS))] for k in (skin, rib))
    w = P.ARM_HALF
    p = yz(top + skin[::-1], -w, w) + both(yz(top + rib[::-1], w - P.RIB_W, w))
    root = box(P.LEFT_LEG[0], P.LEG_X1, P.LEG_REAR_Y, P.LEG_FRONT_Y, 0, BIG)         # thick band that joins legs and clamp screws
    root -= box(P.POST_R - P.CLAMP_SCREW_X, P.CLAMP_SCREW_X - P.POST_R, -BIG, BIG, 0, BIG)
    p = (p + (yz(top + rib[::-1], P.LEFT_LEG[0], P.LEG_X1) & root)) & keep
    p -= rod_x(P.SWING_R, -BIG, BIG, P.PIVOT_Y, P.PIVOT_Z)
    p += _leg(P.LEG_X0, P.LEG_X1) + _leg(*P.LEFT_LEG)
    p = soft(p)
    for x, y in clamp_screws():
        p -= rod_z(P.INSERT_BORE / 2, 0, BIG, x, y)
    p -= rod_x(P.M2_CLEAR / 2, P.LEG_X0 - EPS, BIG, P.PIVOT_Y, P.PIVOT_Z) + rod_x(P.HORN_CLEAR / 2, P.LEG_X0 - EPS, BIG, *horn_tip())
    p -= rod_x(P.PIN_D / 2 + P.FIT, -BIG, 0, P.PIVOT_Y, P.PIVOT_Z)
    return one(p)


def horn_angle():
    return math.atan2(arm_top(P.LEG_FRONT_Y) - P.PIVOT_Z, P.LEG_FRONT_Y - P.PIVOT_Y - P.LEG_R)


def horn_tip():
    """(y, z) of the servo arm's tapped hole."""
    return P.PIVOT_Y + P.HORN_L * math.cos(horn_angle()), P.PIVOT_Z + P.HORN_L * math.sin(horn_angle())


def horn_shape():
    """Servo arm, pointing along the leg."""
    a = horn_angle()
    x0, x1 = P.HORN_X0, P.HORN_X0 + P.HORN_T
    r, tip = P.HORN_R, P.HORN_TIP_R
    bar = rod_x(r, x0, x1) + rod_x(tip, x0, x1, P.HORN_L)
    k = math.asin((r - tip) / P.HORN_L)
    pts = [(r * math.sin(k), r * math.cos(k)), (P.HORN_L + tip * math.sin(k), tip * math.cos(k))]
    bar += yz(pts + [(y, -z) for y, z in pts[::-1]], x0, x1)
    return bd.Pos(0, P.PIVOT_Y, P.PIVOT_Z) * bd.Rot(math.degrees(a), 0, 0) * bar


def horn():
    return one(horn_shape() - rod_x(P.M2_CLEAR / 2, 0, BIG, P.PIVOT_Y, P.PIVOT_Z) - rod_x(P.HORN_TAP / 2, 0, BIG, *horn_tip()))


def pivot_pin():
    x = P.LEFT_LEG[0]
    return one(rod_x(P.PIN_D / 2, x - EPS, P.JOURNAL[1], P.PIVOT_Y, P.PIVOT_Z)
               + rod_x(P.PIN_HEAD_D / 2, x - P.PIN_HEAD_T - P.FIT, x - P.FIT, P.PIVOT_Y, P.PIVOT_Z))


# --------------------------------------------------------------------------------------------------- bracket
def bracket():
    z0, z1 = P.DECK_Z, P.DECK_Z + P.DECK_T
    p = box(-P.BRACKET_X, P.BRACKET_X, *P.BRACKET_Y, z0, z1)
    p += box(-P.BRIDGE_X, P.BRIDGE_X, P.BRACKET_Y[1] - EPS, P.BRIDGE_Y1, z0, z1)
    wy, run = P.MOTOR_HALF_Y + P.FIT, (P.WING_X - P.BRACKET_X) / math.tan(math.radians(P.SHALLOW))
    wing = bd.Polygon((P.BRACKET_X - P.WALL, P.REAR_AXLE_Y - wy), (P.BRACKET_X, P.REAR_AXLE_Y - wy), (P.WING_X, P.REAR_AXLE_Y - wy + run),
                      (P.WING_X, P.REAR_AXLE_Y + wy - run), (P.BRACKET_X, P.REAR_AXLE_Y + wy), (P.BRACKET_X - P.WALL, P.REAR_AXLE_Y + wy), align=None)
    p += both(bd.extrude(bd.Pos(0, 0, z0) * wing, amount=P.DECK_T, dir=(0, 0, 1)))
    x1 = P.EAR_X
    hood = P.COWL_TOP + P.HOOD_GAP
    p += box(P.JOURNAL[0], P.HORN_X0, P.COWL_Y - P.TRAY_T, P.COWL_Y, z0, hood + P.HOOD_T)
    p += box(P.JOURNAL[0], P.HORN_X0, P.COWL_Y - P.TRAY_T, P.HOOD_Y1, hood, hood + P.HOOD_T)
    p += box(*P.JOURNAL, P.COWL_Y - P.TRAY_T, P.PIVOT_Y, z0, hood + P.HOOD_T)
    p += box(P.JOURNAL[0], P.LEG_X0 - P.FIT, P.COWL_Y - P.TRAY_T, P.PIVOT_Y - P.HORN_R - P.WALL, hood, hood + P.HOOD_T)   # reaches out over the servo's ear
    p -= box(P.JOURNAL[1] + P.POST_R, x1 - P.EAR_BOSS_L - P.POST_R, P.PIVOT_Y - P.POST_R, P.SERVO_Y, 0, P.PIVOT_Z)   # servo lead passes the deck here
    sy = P.SERVO_Y
    reach = P.EAR_HOLE + P.POST_R
    hy, hz = P.SERVO_L / 2 + 2 * P.FIT, P.SERVO_W / 2 + 2 * P.FIT
    top = P.PIVOT_Z + P.POST_R                     # open above: the servo drops in
    p += box(x1 - P.SERVO_WALL_T, x1, sy - reach, sy + reach, z0, top)
    for s in (1, -1):
        ya, yb = (sy + hy, sy + reach) if s > 0 else (P.COWL_Y - EPS, sy - hy)
        p += box(x1 - P.EAR_BOSS_L, x1, ya, yb, z0, P.PIVOT_Z + P.POST_R)
    j0, j1 = P.JOURNAL
    r = P.LEG_R
    y0, y1 = P.PIVOT_Y - 2 * r, P.PIVOT_Y + 2 * r
    p += yz([(y0, z0), (y1, z0), (y1, z1), (P.PIVOT_Y + r, P.PIVOT_Z), (P.PIVOT_Y + r / 2, P.PIVOT_Z + r),
             (P.PIVOT_Y - r / 2, P.PIVOT_Z + r), (P.PIVOT_Y - r, P.PIVOT_Z), (y0, z1)], j0, j1)
    p -= box(-BIG, BIG, sy - hy, sy + hy, P.PIVOT_Z - hz, hood) & box(P.EAR_X - P.EAR_BOSS_L - EPS, BIG, -BIG, BIG, 0, BIG)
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
    foot, *rest = P.CHEEK_LINE
    line = [foot, *[(y, z - P.LIP_DROP) for y, z in rest]]
    line = offset_line(line, inset) if inset else line
    rear = line[-1][0] + inset
    if inset:
        roof = ceiling()                                  # flat behind the slope
        line = [crossing(*line[:2], (0, -BIG), (1, -BIG)), line[1], crossing(*line[1:3], (0, roof), (1, roof)), (rear, roof)]
        floor = -BIG
    else:
        floor = line[0][1]
    outline = line + [(rear, floor)]
    x0, x1 = (P.CHEEK_X0 + P.COVER_WALL, BIG) if inset else (P.CHEEK_X0, P.CHEEK_X1)
    p = yz(outline, x0, x1) & front_facet(inset) & rear_facet(inset)
    if not inset:
        return p
    # near the free outer edge the skin's underside runs level, so the edge ends square and not in a feather
    slope, top = P.CHEEK_LINE[1:3], P.REAR_TOP - (P.CHEEK_X1 - P.CHEEK_X0) * P.REAR_DROP - P.EDGE_T
    top = min(top, ceiling())
    down = (P.CHEEK_X1 - P.CHEEK_X0) * P.FRONT_DROP + P.EDGE_T
    edge = [(y, height(slope, y) - down) for y in (0, slope[1][0])]
    edge = [edge[0], crossing(*edge, (0, top), (1, top)), (rear, top)]
    return p + yz([*edge, (rear, -BIG), (0, -BIG)], x0, x1)


def block_room():
    """Space for the fork block under the cheek's front end."""
    top = P.BLOCK_TOP + 2 * P.FIT
    slope = P.CHEEK_LINE[1:3]
    # the skin runs out on this level cut: trim it where it is still EDGE_T high
    trim = [(P.CHEEK_X0 + (height(slope, y) - top - P.EDGE_T) / P.FRONT_DROP, y) for y in (0, P.CHASSIS_FRONT_Y - P.POST_R * 4)]
    beyond = bd.extrude(bd.Polygon(*trim, (BIG, trim[1][1]), (BIG, 0), align=None), amount=BIG)
    return box(P.CHEEK_X0 + P.COVER_WALL, BIG, -BIG, 0, -BIG, top) + beyond


def _roof():
    """Channel roof under the arm, its steep front and its rear wall."""
    def line(d):
        pts = shovel_offset(-d)[1:]
        return [crossing(*pts[:2], (0, 0), (1, 0)), *pts[1:]]
    half = P.CHEEK_X0 + P.COVER_WALL
    up, low = line(P.ROOF_D), line(P.ROOF_D + P.ROOF_T)
    level = [(0, ceiling()), (1, ceiling())]
    low = [q for q in low if q[1] < ceiling()]
    low += [crossing(low[-1], line(P.ROOF_D + P.ROOF_T)[len(low)], *level), (P.SHOVEL_LINE[-1][0], ceiling())]
    keep = box(-half, half, P.ROOF_REAR_Y, 0, P.CHEEK_LINE[0][1], BIG)
    rear = yz([(P.ROOF_REAR_Y, height(up, P.ROOF_REAR_Y)), (P.ROOF_REAR_Y, wall_foot()),
               (P.ROOF_REAR_Y + P.ROOF_T, wall_foot()), (P.ROOF_REAR_Y + P.ROOF_T, height(up, P.ROOF_REAR_Y + P.ROOF_T))], -half, half)
    (ya, za), (yb, zb) = P.CHEEK_LINE[:2]
    keep &= below((0, ya, za), (0, zb - P.LIP_DROP - za, ya - yb))       # flush with the cheeks' front
    slab = (yz(up + low[::-1], -half, half) & keep) - box(-P.CHEEK_X0, P.CHEEK_X0, -BIG, 0, 0, P.NOSE_Z)
    # solid between the slab's underside and the cheek skin, so there is no thin step beside the wall
    over = yz([*low, (low[-1][0], BIG), (low[0][0], BIG)], P.CHEEK_X0, P.CHEEK_X1)
    wide = (over & box(-BIG, BIG, P.ROOF_REAR_Y, 0, P.CHEEK_LINE[0][1], BIG) & _cheek()) - block_room()
    return slab + rear + both(wide), low


def wall_foot():
    """Lower edge of the cover's walls over the bracket."""
    return P.DECK_Z + P.DECK_T + 0.3


def cover():
    p = _cheek() - _cheek(P.COVER_T)
    roof, low = _roof()
    # inner walls end at the roof; only the nose ahead of the chassis runs down to the floor
    nose = P.CHASSIS_FRONT_Y + 3 + P.FIT          # RULE: 3 mm off the front wall
    under = yz([(nose, -BIG), (nose, height(low, nose)), *[q for q in low if P.ROOF_REAR_Y < q[0] < nose],
                (P.ROOF_REAR_Y, height(low, P.ROOF_REAR_Y)), (P.ROOF_REAR_Y, wall_foot()), (-BIG, wall_foot()), (-BIG, -BIG)],
               P.CHEEK_X0 - EPS, P.CHEEK_X0 + P.COVER_WALL + EPS)
    p -= under
    relief = box(P.CHEEK_X0 - EPS, P.RELIEF_X, -BIG, P.RELIEF_Y, 0, BIG)
    p += (box(P.CHEEK_X0, P.RELIEF_X + P.COVER_WALL, P.CHEEK_LINE[-1][0], P.RELIEF_Y + P.COVER_WALL, wall_foot(), BIG) & _cheek())
    p -= box(-BIG, BIG, -BIG, nose, -BIG, wall_foot()) & box(P.CHEEK_X0 + P.COVER_WALL, BIG, -BIG, -BIG / 2, -BIG, BIG)
    p -= block_room()
    for x, y in P.COVER_SCREWS:
        seat = cover_seat(x, y)
        rear = y == P.COVER_SCREWS[-1][1]                # this one runs into the rear wall
        y0, y1 = (P.CHEEK_LINE[-1][0], P.RELIEF_Y + P.COVER_WALL) if rear else (y - P.BOSS_BACK, 0)       # the front one runs forward until the skin meets it
        boss = box(P.CHEEK_X0 + P.COVER_WALL, P.IN_X - P.MATE_GAP if rear else P.CHEEK_X1, y0, y1, seat - P.SEAT_T, BIG)
        if not rear:                                     # its back leans to the rear, its side leans out to the skin's free edge
            (ya, za), (yb, zb) = P.CHEEK_LINE[1:3]
            lean = math.tan(math.radians(P.SHALLOW))
            foot = (P.CHEEK_X1, ya, za - (P.CHEEK_X1 - P.CHEEK_X0) * P.FRONT_DROP - P.EDGE_T)
            boss &= below(foot, (lean, (zb - za) / (yb - ya), -1))
            tip = height(P.CHEEK_LINE[1:3], y0)
            boss += yz([(y0, seat - P.SEAT_T), (y0, tip), (y0 - (tip - seat + P.SEAT_T) * P.BACK_LEAN, tip)], P.CHEEK_X0 + P.COVER_WALL, P.CHEEK_X1) & below(foot, (lean, (zb - za) / (yb - ya), -1))
        p += boss & _cheek()
    p -= relief
    p = soft(both(p) + roof)
    for x, y in P.COVER_SCREWS:
        p -= both(rod_z(P.M2_CLEAR / 2, 0, BIG, x, y) + bd.Pos(0, 0, cover_seat(x, y)) * counterbore(HEAD_POCKET_R, BIG, x, y))
    p = one(p - rod_x(P.PIN_ACCESS_R, -BIG, BIG, P.PIVOT_Y, P.PIVOT_Z))
    # head pockets open on a slope: break the thin downhill side of their mouths
    for x, y in P.COVER_SCREWS[:1]:                       # the rear pair opens on the flatter part
        for s in (1, -1):
            mouth = [e for e in p.edges() if e.geom_type not in (bd.GeomType.CIRCLE, bd.GeomType.LINE)
                     and math.dist((e.center().X, e.center().Y), (s * x, y)) < 2 * HEAD_POCKET_R and e.center().Z > cover_seat(x, y) + EPS]
            q = fillet(p, mouth, P.MOUTH_R) if mouth else None
            p = q or p
    return p


# --------------------------------------------------------------------------------------------------- chassis
def under_rim():
    """Space under the tub's rim: it follows the cheeks, level across the inner half of the wall so it has no feather."""
    x = P.HALF_W - P.WALL / 2 - P.CHEEK_X0
    ya = P.CHEEK_LINE[1][0]
    rear = P.REAR_Y - EPS
    ends = [(y, height(P.CHEEK_LINE[1:3], y) - x * P.FRONT_DROP) for y in (ya, rear)]
    return front_facet() & rear_facet() & yz([*ends, (rear, 0), (ya, 0)], 0, BIG)


def _corbel(x0, y0, y1, top, lip=P.INSERT_L + 2.4):
    """Screw block on the side wall up to `top`, below the rim; 45 degrees underneath so it prints without support."""
    return Bracket((x0, P.HALF_W - P.WALL / 2, y0, y1), top - lip, "+x").solid(top) & under_rim()


def motor_seat():
    """Two saddles under a drive motor between two long ribs, and a stop at its end bell. It drops in; the bracket holds it down."""
    m, x0, x1 = P.MOTOR, P.MOTOR_X - P.MOTOR_HALF_Z, P.IN_X - 2 * P.R_UP
    stop = Stop(-1, m.width / 2 + P.FIT - P.TRAY_T, P.WALL, m.height / 2 + P.STOP_UP, P.FIT)
    return MotorSeat("motor", m, P.MOTOR_X, P.REAR_AXLE_Y, P.REAR_AXLE_Z, ((x0, x0 + P.SADDLE_W), (x1 - P.SADDLE_W, x1)), P.TRAY_T, P.FIT, P.FIT,
                     stop, P.SHAFT_ROOM, m.height / 2 + P.RIB_ABOVE, under=0.0, way=0.0, walls=(x0, P.HALF_W - P.WALL / 2))


PLAN = Plan.rect(P.HALF_W, P.REAR_Y, P.CHASSIS_FRONT_Y)
CHASSIS = Chassis(
    # `soft` rounds every inside corner of the finished tub, so the plan leaves them square
    Shell(PLAN, P.WALL, P.BELLY_Z, P.FLOOR_Z, P.CHASSIS_TOP, tuple(Post(x, y, P.POST_R) for x, y in P.BRACKET_SCREWS[2:]), corner_r=0.0, notch_r=0.0),
    Lid(PLAN, P.CHASSIS_TOP, P.CHASSIS_TOP + P.COVER_T),        # height only: the orange cover follows the cheeks, see `cover`
    motors=(motor_seat(),),
    bays=(Rails("battery", P.BATTERY.at(0, P.BATTERY_Y, P.FLOOR_Z + P.PAD), P.TRAY_T, P.TRAY_H, P.TRAY_FIT, P.BATTERY_SHARE),
          Rails("rx_esc", P.ESC.at(0, P.ESC_Y, P.FLOOR_Z + P.PAD), P.TRAY_T, P.TRAY_H, P.TRAY_FIT, P.ESC_SHARE)),
)


def round_front(foot):
    """Foot plate with its front corners and top front edge rounded, to clear the rounded pocket it sits in."""
    front = foot.edges().group_by(bd.Axis.Y)[-1]
    return foot.fillet(P.R_UP, front.filter_by(bd.Axis.Z) + front.filter_by(bd.Axis.X).group_by(bd.Axis.Z)[-1])


def outside():
    """The tub's outside: the plain box under the sloped rim, low behind the cheeks, at the front and over the bracket's posts."""
    y0, y1, w, x = P.REAR_Y, P.CHASSIS_FRONT_Y, P.WALL, P.IN_X
    body = CHASSIS.shell.block() & both(under_rim() & box(0, BIG, -BIG, BIG, 0, BIG))
    body -= box(-BIG, BIG, -BIG, P.COVER_SCREWS[-1][1] - P.POST_R, P.REAR_H, BIG)          # low here: the pivot pin goes in from the side
    body -= box(-x, x, y0 + w, y1 - w, P.DECK_Z, BIG) + box(-x, x, y1 - w, BIG, P.CHASSIS_FRONT_H, BIG)
    body -= box(-P.BLOCK_X[0], P.BLOCK_X[0], y1 - w, BIG, P.CHASSIS_NOSE_H, BIG)
    return body


def finish(body):
    """The wall's top comes down to the seats of the cover screws on a slope; then every inside corner is rounded."""
    rise = P.POST_R * math.tan(math.radians(P.SHALLOW))
    for x, y in P.COVER_SCREWS:
        top = post_top(x, y)
        body -= both(yz([(y + 2 * P.POST_R, top), (y - P.POST_R, top), (y - 2 * P.POST_R, top + rise), (y - 2 * P.POST_R, BIG), (y + 2 * P.POST_R, BIG)],
                        x - P.POST_R - EPS, BIG))
    return soft(body)


def pod_feet():
    """Right-hand plates that carry the pod: under the fork block and under the guard's waist."""
    z0, z1, y1 = P.BELLY_Z, P.TONGUE_TOP, P.CHASSIS_FRONT_Y
    foot = box(*P.BLOCK_FOOT_X, P.FOOT_TYRE_Y, P.BLOCK_FOOT_Y1, z0, z1)
    root = box(P.BLOCK_X[0], P.FOOT_ROOT_X, y1 - EPS, P.FOOT_ROOT_Y, z0, z1)
    wx, wy = P.WAIST_SCREW
    tab = box(P.HALF_W - P.WALL, wx + P.POST_R, wy - P.POST_R, wy + P.POST_R, z0, z1)
    return [round_front(foot), root, tab.fillet(P.BEND_R, tab.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.X)[-1])]


def screw_blocks():
    """Right-hand blocks for the cover screws, the bracket's rear screws and the front axle."""
    out = [_corbel(x - P.POST_IN, y - P.POST_R, y + P.POST_R, post_top(x, y)) for x, y in P.COVER_SCREWS]
    sx, sy = P.BRACKET_SCREWS[0]
    out.append(_corbel(sx - P.POST_R, P.REAR_AXLE_Y + P.MOTOR_HALF_Y + P.FIT, sy + P.POST_R, P.DECK_Z))     # its rear face is the motor's front rib
    axle = box(P.AXLE_BOSS_X, P.IN_X + EPS, P.FRONT_AXLE_Y - P.AXLE_BOSS_R, P.CHASSIS_FRONT_Y - P.WALL / 2, P.BELLY_Z, P.CHASSIS_FRONT_H)
    return [*out, axle & under_rim()]


def bores():
    """Right-hand holes for the inserts and for the pod screws, countersunk from below."""
    out = [rod_x(P.AXLE_INSERT_BORE / 2, 0, BIG, P.FRONT_AXLE_Y, P.FRONT_AXLE_Z)]
    out += [insert_bore(x, y, post_top(x, y)) for x, y in P.COVER_SCREWS]
    csk = bd.Cone(P.CSK_D / 2, P.M2_CLEAR / 2, (P.CSK_D - P.M2_CLEAR) / 2, align=(C, C, LO)) + rod_z(P.M2_CLEAR / 2, 0, BIG, 0, 0)
    return out + [bd.Pos(x, y, P.BELLY_Z) * csk for x, y in (P.BLOCK_SCREW, P.WAIST_SCREW)]


def chassis():
    pad = bd.Pos(P.IN_X - P.PAD_H, P.REAR_AXLE_Y, P.REAR_AXLE_Z) * bd.Rot(0, 90, 0) * bd.Cone(P.PAD_R, P.PAD_R + P.PAD_RUN, P.PAD_H, align=(C, C, LO))
    (sw_y, sw_z), (sw_l, sw_h, _) = P.SWITCH_YZ, P.SWITCH_SIZE
    sl, sh = sw_l / 2 + P.SLEEVE_T, sw_h / 2 + P.SLEEVE_T
    sleeve = _corbel(P.IN_X - P.WALL, sw_y - sl, sw_y + sl, sw_z + sh, 2 * sh)
    p = CHASSIS.tub([*(both(a) for a in (pad, *pod_feet(), *screw_blocks())), sleeve], block=outside(), finish=finish)
    tools = bores()
    p = cut(p, *tools, *[mirror_x(t) for t in tools], *[insert_bore(x, y, P.DECK_Z) for x, y in P.BRACKET_SCREWS])
    lx, ly = sw_l / 2 + P.FIT, sw_h / 2 + P.FIT
    return cut(p, box(P.IN_X - 2 * P.WALL, BIG, sw_y - lx, sw_y + lx, sw_z - ly, sw_z + ly))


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
    # the guard's hollow starts where its inner face passes the front shell's, so there is no step
    (xa, ya), (xb, yb) = next((a, b) for a, b in zip(inner_pts, inner_pts[1:]) if a[0] >= P.SHELL_X > b[0])
    room_y = ya + (yb - ya) * (xa - P.SHELL_X) / (xa - xb)
    inner = bd.extrude(_plan(bd.Spline(*inner_pts), x_in - 2 * BIG, inner_pts[0][1], inner_pts[-1][1] - EPS), amount=BIG)
    shell -= room & box(-BIG, BIG, -BIG, room_y, -BIG, BIG)
    shell -= box(0, P.SHELL_X, room_y, P.BLOCK_REAR_Y, 0, BIG)
    p = shell + box(P.BLOCK_X[0], P.POD_OUTER[0][0] + EPS, P.BLOCK_REAR_Y, 0, 0, BIG)
    p &= yz([(0, z0), *P.POD_TOP_LINE, (P.POD_TOP_LINE[-1][0], z0)], 0, BIG)
    p &= below((0, 0, z0), (0, 1, P.BLOCK_LEAN))
    p = one(p)
    p = soften(p, P.R_UP, P.R_FLOOR, lambda e: abs(e.center().Y - P.BLOCK_REAR_Y) > EPS)       # block's rear corner first, while its ends are plain
    mids = [(e, e.position_at(0.5)) for e in p.edges()]
    rim = [e for e, m in mids if m.X > P.AXLE_HEAD_X and m.Y > P.POD_TOP_LINE[1][0] and abs(m.Z - P.BLOCK_TOP) < EPS]
    p = fillet(p, rim, P.POD_RIM_R) or p
    wx, wy = P.WAIST_SCREW
    top = P.TONGUE_TOP + P.WAIST_BOSS_H
    face, far = wx + P.POST_R, P.PAD_HALF + (P.POST_R * 2) / P.PAD_TAPER
    plan = bd.Polygon((face, wy - P.PAD_HALF), (face, wy + P.PAD_HALF), (face - P.POST_R * 2, wy + far), (face - P.POST_R * 2, wy - far), align=None)
    boss = bd.extrude(plan, amount=BIG, dir=(0, 0, 1)) & below((face, wy, top), (P.PAD_STEEP, 0, 1))
    boss = (boss & box(-BIG, BIG, -BIG, BIG, z0, BIG) & yz([(0, z0), *P.POD_TOP_LINE, (P.POD_TOP_LINE[-1][0], z0)], 0, BIG)) - inner
    r = P.POST_R + P.WAIST_ROOM
    notch = box(0, BIG, wy - r, wy + r, 0, P.TONGUE_TOP)
    p = p + boss - notch.fillet(P.R_UP, notch.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Z)[-1])
    fx0, fx1 = P.BLOCK_FOOT_X
    p = soft(p)
    front = P.BLOCK_FOOT_Y1 + P.FIT
    foot = box(P.FORK_X, P.SHELL_X, P.BLOCK_REAR_Y - P.R_UP, front, 0, P.TONGUE_TOP)
    corner = [e for e in foot.edges() if e.center().X > P.SHELL_X - EPS and e.center().Z > EPS and e.center().Y > P.BLOCK_REAR_Y + EPS]
    corner += foot.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Y)[-1].group_by(bd.Axis.Z)[-1]
    p -= foot.fillet(P.R_UP, corner)
    root = box(0, P.BLOCK_FOOT_X[0], P.CHASSIS_FRONT_Y - P.WALL, P.FOOT_ROOT_Y + P.CORNER_GAP, 0, P.TONGUE_TOP)
    p -= root.fillet(P.R_UP, root.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Y)[-1].group_by(bd.Axis.Z)[-1])
    a = math.radians(P.HOLE2_DEG)
    out = (math.cos(a), math.sin(a), 0)
    p -= bd.Plane(origin=P.HOLE2_AT, z_dir=out) * bd.Pos(0, 0, P.HOLE2_FLAT) * bd.Box(BIG, BIG, BIG, align=(C, C, LO)) & box(-BIG, BIG, -BIG, BIG, P.TONGUE_TOP, BIG)
    p = soft(p)
    t = P.FORK_T / 2 + P.PRESS
    p -= box(P.FORK_X - t, P.FORK_X + t, P.FORK_REAR_Y, EPS, 0, P.FORK_TOP[1] + 2 * P.PRESS)
    y, z = P.FORK_SCREW
    p -= rod_x(P.M2_CLEAR / 2, 0, P.FORK_X, y, z) + bd.Pos(P.BLOCK_X[0], y, z) * bd.Rot(0, 90, 0) * bd.Cone(P.CSK_D / 2, 0, P.CSK_D / 2, align=(C, C, LO))
    p -= rod_x(P.M2_TAP / 2, P.FORK_X, P.BLOCK_X[0] + P.FORK_SCREW_L + P.FIT, y, z)
    p -= insert_bore(*P.BLOCK_SCREW, P.TONGUE_TOP, True, P.M2_CLEAR / 2) + insert_bore(*P.WAIST_SCREW, P.TONGUE_TOP, True, P.M2_CLEAR / 2)
    ay, az = P.FRONT_AXLE_Y, P.FRONT_AXLE_Z
    p -= rod_x(P.M2_CLEAR / 2, P.SHELL_X - EPS, BIG, ay, az) + bd.Pos(P.AXLE_HEAD_X, ay, az) * bd.Rot(0, 90, 0) * counterbore(P.HOLE_D / 2, BIG)
    return one(p - bd.Plane(origin=P.HOLE2_AT, z_dir=out) * bd.Pos(0, 0, -P.HOLE2_DEPTH) * counterbore(P.HOLE2_R, BIG))


def fork():
    """+X fork: aluminium plate on edge."""
    (ty, tz), (fy, fz) = P.FORK_TIP, P.FORK_TOP
    z0 = P.BELLY_Z + P.FIT
    step = P.TONGUE_TOP + 2 * P.FIT
    pts = [(ty, tz), (ty, tz + P.FORK_TIP_H), (fy, fz), (P.FORK_REAR_Y, fz), (P.FORK_REAR_Y, step), (P.FORK_STEP_Y, step), (P.FORK_STEP_Y, z0), (0, z0)]
    p = one(yz(pts, P.FORK_X - P.FORK_T / 2, P.FORK_X + P.FORK_T / 2))
    p = p.fillet(1, [min(p.edges().filter_by(bd.Axis.X), key=lambda e: math.dist((e.center().Y, e.center().Z), (P.FORK_STEP_Y, step)))])
    return one(p - rod_x(P.M2_CLEAR / 2, 0, BIG, *P.FORK_SCREW))


# ------------------------------------------------------------------------------------------- wheels and belts
def _turned(profile):
    """Solid of revolution about X from (x, r) points."""
    return bd.revolve(bd.Plane.XY * bd.Polygon(*profile, align=None), bd.Axis.X)


def _pulley(x0, pitch_r, r_in):
    """(x, r) outline of the round belt groove, from its inner face x0 to the wheel side."""
    f, g, n = P.FLANGE_T, P.GROOVE_R, 12
    top, c = pitch_r + P.FLANGE_H, pitch_r - P.BELT_CS / 2 + g
    arc = [(x0 + f + g - g * math.cos(math.pi * i / n), c - g * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return [(x0, r_in), (x0, top), (x0 + f, top), *arc, (x0 + f + 2 * g, top)]


PULLEY_X0 = P.BELT_X - P.GROOVE_W / 2 - P.FLANGE_T


def front_hub():
    """+X micro hub on the axle spacer: belt groove inboard, white flange outboard."""
    c, seat = P.FRONT_X, P.FRONT_D / 2 - P.FRONT_TYRE_T
    end = P.FRONT_X0 + P.FRONT_W
    line = [(x - c, r) for x, r in _pulley(PULLEY_X0, P.FRONT_PITCH_R, P.SPACER_D / 2 + P.FIT)]
    out = P.SHELL_X - P.HUB_GAP - c
    lip = end - c + P.PRESS
    line += [(line[-1][0], seat), (lip, seat), (lip, seat + P.LIP_H), (out, seat + P.LIP_H), (out, P.SPACER_D / 2 + P.FIT)]
    return one(_turned(line))


def rear_hub():
    """+X hub pressed on the gearmotor's D shaft: belt groove inboard, dished wheel outboard."""
    c, seat = P.REAR_X, P.REAR_D / 2 - P.REAR_TYRE_T
    h = P.REAR_W / 2
    x0 = PULLEY_X0 - c
    line = [(x, max(r, 0)) for x, r in [(a - c, b) for a, b in _pulley(PULLEY_X0, P.REAR_PITCH_R, 0)]]
    bore_end = P.IN_X - P.MOTOR_GAP + P.SHAFT_L - c + P.SHAFT_END
    nose = bore_end + P.HUB_NOSE_T
    rim_in = seat - P.HUB_RIM_T
    web = -h + P.HUB_WEB_T
    line += [(line[-1][0], seat), (h, seat), (h, rim_in), (web, rim_in), (web, P.HUB_R), (nose, P.HUB_R), (nose, 0)]
    p = one(_turned(line))
    r = P.SHAFT_D / 2 + P.PRESS
    return one(p - (rod_x(r, x0 - EPS, bore_end) & box(-BIG, BIG, -BIG, BIG, -BIG, P.D_FLAT + P.PRESS)))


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
    return one(p - rod_x(P.M2_CLEAR / 2 - P.PRESS, 0, BIG, P.FRONT_AXLE_Y, P.FRONT_AXLE_Z))


def _sides(name, fn):
    return {f"{name}_r": fn, f"{name}_l": lambda: mirror_x(fn())}


PARTS = {"shovel": shovel, "clamp": clamp, "arm": arm, "horn": horn, "pivot_pin": pivot_pin, "bracket": bracket,
         "cover": cover, "chassis": chassis,
         **_sides("pod", pod), **_sides("fork", fork), **_sides("hub_f", front_hub), **_sides("hub_b", rear_hub),
         **_sides("wheel_f", lambda: _tyre(P.FRONT_D, P.FRONT_W, P.FRONT_TYRE_T)),
         **_sides("wheel_b", lambda: _tyre(P.REAR_D, P.REAR_W, P.REAR_TYRE_T)),
         **_sides("belt", belt), **_sides("spacer", spacer)}
