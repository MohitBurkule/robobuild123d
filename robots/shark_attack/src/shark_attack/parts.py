"""Shark Attack manufactured parts, built in world coordinates at rest (floor Z = 0)."""
import math

import build123d as bd

from robot.cad import gears

from . import params as P
from .soften import soften

BIG = 200.0
C, LOW = bd.Align.CENTER, bd.Align.MIN
DOWN = (0, 0, -1)


# ------------------------------------------------------------------------------------------------------- helpers
def prism(yz, x0, x1):
    """Solid between x0 and x1 with the given (y, z) outline."""
    face = bd.make_face(bd.Polyline(*[(0, y, z) for y, z in yz], close=True))
    return bd.Pos(x0, 0, 0) * bd.extrude(face, amount=x1 - x0, dir=(1, 0, 0))


def plan(xy, z0, z1):
    """Solid between z0 and z1 with the given (x, y) outline."""
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*xy, close=True)), amount=z1 - z0, dir=(0, 0, 1))


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def both(part):
    """The part and its mirror image across the centre plane."""
    return part + bd.mirror(part, bd.Plane.YZ)


def rod(at, direction, r, length, back=0.0):
    """Cylinder from `back` before the point `at`, `length` along `direction`."""
    d = bd.Vector(*direction)
    return bd.Plane(origin=bd.Vector(*at) - d * back, z_dir=d) * bd.Cylinder(r, length + back, align=(C, C, LOW))


def x_rod(x0, x1, yz, r):
    return rod((x0, *yz), (1, 0, 0), r, x1 - x0)


def bore(at, direction, extra=P.BORE_EXTRA):
    """Insert bore, its blind end rounded so that it is no notch."""
    depth = P.INSERT_L + extra
    b = bd.Cylinder(P.BORE_D / 2, depth + 1, align=(C, C, LOW))
    b = bd.fillet(b.edges().sort_by(bd.Axis.Z)[-1], P.BORE_D / 3)
    return bd.Plane(origin=at, z_dir=direction) * bd.Pos(0, 0, -1) * b


# --------------------------------------------------------------------------------------------------- screw tables
def plate_screws():
    """(x, (y, z)) on the plate face: upper right, lower right, upper left, lower left."""
    return [(s * x, P.plate(z)) for s in (1, -1) for x, z in P.PLATE_SCREWS]


def panel_screws(side):
    return [(side * P.PANEL_X, y, z) for y, z in P.PANEL_SCREWS]


def lid_screws():
    """(x, y, seat z): front pair on the raised pads, rear pair on the rim."""
    return ([(s * P.LID_SCREW[0], P.LID_SCREW[1], P.PAD_TOP) for s in (1, -1)]
            + [(s * P.LID_REAR[0], P.LID_REAR[1], P.TUB_TOP + P.LID_T) for s in (1, -1)])


def servo_screws():
    return [(P.SERVO_Y + s * P.EAR_PITCH, P.AXIS_Z) for s in (-1, 1)]


# --------------------------------------------------------------------------------------------------------- tub
def outline(inset=0.0, front=P.PLATE_BOT[1]):
    """Plan of the tub: straight sides, rear corners folded in like the side panels."""
    k = inset * math.tan(math.radians(22.5))
    x, y, f = P.TUB_X, P.PANEL_CORNER_Y + P.PLAN_CUT, P.PANEL_FOLD
    right = [(x - inset, front), (x - inset, y + k), (x - f - k, y - f + inset)]
    return right + [(-a, b) for a, b in reversed(right)]


def behind_nose(depth):
    """Everything on the robot side of the plane `depth` behind the plate face."""
    a, b = P.plate(-P.BIG_Z, depth), P.plate(P.BIG_Z, depth)
    return prism([a, b, (-BIG, b[1]), (-BIG, a[1])], -BIG, BIG)


def hull(z0, z1, front=P.PLATE_BOT[1]):
    """Outside of the tub, its folded corners rounded to sit inside the side panels."""
    solid = plan(outline(0, front), z0, z1)
    corner = P.PANEL_CORNER_Y + P.PLAN_CUT
    edges = [e for e in solid.edges().filter_by(bd.Axis.Z) if abs((e @ 0.5).Y - corner) < P.SNUG]
    return bd.fillet(edges, P.CORNER_R)


def seat_depth(i):
    """Depth of plate screw i's insert under the plate face: the upper ones sit on pads through the comb's layer."""
    return P.STACK if i % 2 else P.PLATE_T


def nose_boss(i, x, z):
    """Boss behind the plate for one plate screw."""
    d = seat_depth(i)
    boss = rod((x, *P.plate(z, d)), P.PLATE_IN, P.BOSS_R if i % 2 else P.UPPER_PAD_R, P.INSERT_L + P.BOSS_END)
    return boss if i % 2 else boss + (rod((x, *P.plate(z, P.STACK)), P.PLATE_IN, P.BOSS_R, P.INSERT_L + P.BOSS_END - P.COMB_T))


def posts():
    """Screw posts and servo ear posts, all standing on the floor."""
    z0, top, r = P.BELLY_Z, P.TUB_TOP, P.BOSS_R
    (fx, fy), (rx, ry) = P.LID_SCREW, P.LID_REAR
    t = both(box(fx - r, P.TUB_X, fy - r, P.LID_FRONT_Y + r, z0, top) + box(rx - r, rx + r, -BIG, ry + r, z0, top))
    for x, y in P.DECK_SCREWS:
        t += box(x - r, x + r, y - r, y + r, z0, P.DECK_Z)
    for _, y, z in panel_screws(1):
        t += both(box(P.TUB_X - P.WALL - P.INSERT_L - P.TIP_WALL, P.TUB_X, y - r, y + r, z0, z + r))
    ex = P.SERVO_X + P.EAR_X0
    for (_, zz), s, length in zip(servo_screws(), (-1, 1), P.EAR_POST_L):
        face = P.SERVO_Y + s * (P.SERVO_L / 2 + P.GAP / 2)
        y0, y1 = sorted((face, face + s * length))
        t += box(ex - P.EAR_POST, ex, y0, y1, z0, zz + P.SERVO_W / 2)
    return t


def arm_post():
    """Middle disc of the three on the pivot, on its post with a wider foot."""
    (y, z), z0 = P.HINGE, P.FLOOR_Z - P.FUSE
    m, w, k = P.ARM_MID_X, P.POST_W / 2, P.KNUCKLE_R
    t = prism([(y - k, z0), (y + k, z0), (y + k, z), (y - k, z)], m - w, m + w) + x_rod(m - w, m + w, (y, z), k)
    return t + box(m + w - 1, P.FOOT_X, y - k, y + k, z0, P.FOOT_Z)


def cradle():
    """Right motor's cradle: ribs front and rear of the gearbox, saddles, end stop under the solder tabs."""
    zb, zt = P.FLOOR_Z - P.FUSE, P.AXLE_Z
    back, face = P.MOTOR_X - P.MOTOR_BACK - P.GAP, P.MOTOR_FACE_X
    y0, y1 = P.WHEEL_Y - P.MOTOR_W / 2 - P.GAP / 2, P.WHEEL_Y + P.MOTOR_W / 2 + P.GAP / 2
    end = face + P.SNUG + P.NECK_T
    c = box(back, end, y0 - P.RIB, y0, zb, zt)
    c += box(face - P.CRADLE_FRONT, end, y1, y1 + P.CRADLE_RIB, zb, zt)
    c += box(face + P.SNUG, end, y0 - P.FUSE, y1 + P.FUSE, zb, zt - P.SHAFT_D)
    for x in P.SADDLES:
        c += box(back + x, back + x + P.RIB, y0 - P.RIB / 2, y1, zb, zt - P.MOTOR_H / 2 - P.SNUG)
    return c + box(back - P.RIB / 2, back, y0, y1, zb, zt - P.TAB_DROP)


def servo_room():
    """The servo's body with a slip gap, cut out of everything near it."""
    l, w, g = P.SERVO_L / 2, P.SERVO_W / 2, P.GAP / 2
    y, z = P.SERVO_Y, P.AXIS_Z
    room = box(P.SERVO_X - P.SERVO_H / 2 - g, P.SERVO_TOP_X, y - l - g, y + l + g, P.FLOOR_Z, z + w + g)
    ears = P.EAR_PITCH + P.EAR_POST_L[0] / 2 + g
    return room + box(P.SERVO_X + P.EAR_X0, P.SERVO_X + P.EAR_X1 + P.RUN, y - ears, y + ears, P.FLOOR_Z, z + w + g)


def battery_fence():
    zb, zt, g = P.FLOOR_Z - P.FUSE, P.FLOOR_Z + P.FENCE_H, P.FENCE_T
    x0, x1 = P.BAT_X - P.BAT_W / 2 - P.GAP, P.BAT_X + P.BAT_W / 2 + P.GAP
    y0, y1 = P.BAT_Y - P.BAT_L / 2 - P.GAP, P.BAT_Y + P.BAT_L / 2 + P.GAP
    third = (y1 - y0) / 3
    f = box(x0 - g, x0, y0, y0 + third, zb, zt) + box(x0 - g, x0, y1 - third, y1, zb, zt)     # leads leave between
    return f + box(x1, x1 + g, P.FENCE_Y0, y1, zb, zt) + box(x0 - g, x1 + g, y1, y1 + g, zb, zt)


def tang(grow=0.0):
    """Tail of a barbed fork behind the plate: taller than the plate's slot, so the plate locks it in."""
    d0, d1, t = P.PLATE_T + P.SNUG - grow, P.PLATE_T + P.TANG_D + grow, P.BARB_T / 2 + grow
    z0, z1 = P.TANG_Z[0] - grow, P.TANG_Z[1] + grow
    return prism([P.plate(z1, d0), P.plate(z0, d0), P.plate(z0, d1), P.plate(z1, d1)], P.BARB_X - t, P.BARB_X + t)


def tub():
    z0, zf, top = P.BELLY_Z, P.FLOOR_Z, P.TUB_TOP
    t = hull(z0, top) & behind_nose(P.STACK)
    t -= plan(outline(P.WALL), zf, top + 1) & behind_nose(P.STACK + P.NOSE_T)
    inside = plan(outline(P.WALL / 2), z0, top) & behind_nose(P.STACK + P.NOSE_T / 2)
    t += posts() & inside
    # notch at the front, arm channel at the rear
    t -= box(-P.NOTCH[1], P.NOTCH[1], P.AXIS_Y - P.KNUCKLE_R, BIG, P.NOTCH[2], BIG)
    slack = P.CHANNEL_X + P.HUMP_T
    t -= box(-slack, slack, -BIG, P.BRIDGE[1], P.BRIDGE[2], BIG)
    t = soften(t + arm_post(), P.FIL)
    t += both(cradle()) + battery_fence()
    l, w = P.SW_L / 2 + P.SNUG, P.SW_W / 2 + P.SNUG
    pad = box(-l - 1, l + 1, -w - 1, w + 1, zf - P.FUSE, zf + P.SW_LIFT + 2) - box(-l, l, -w, w, zf + P.SW_LIFT, BIG)
    slot = box(-P.SW_SLOT[0] / 2, P.SW_SLOT[0] / 2, -P.SW_SLOT[1] / 2, P.SW_SLOT[1] / 2, 0, zf + P.SW_LIFT + 1)
    here = bd.Pos(P.SW_X, P.SW_Y, 0)
    t = t + here * pad - here * slot
    for i, (x, (_, z)) in enumerate(plate_screws()):
        t += nose_boss(i, x, z)
    # pockets for the barbed forks' tangs
    t += both(tang(P.RIB)) & behind_nose(P.STACK) & plan(outline(), z0, top)
    t -= both(tang(P.SNUG))
    # openings: wheels, servo and its gear sector
    half = P.WHEEL_W / 2 + P.RUN
    t -= both(box(P.WHEEL_X - half, P.WHEEL_X + half, P.WHEEL_Y - P.WELL, P.WHEEL_Y + P.WELL, 0, zf + P.FUSE))
    t -= x_rod(P.SERVO_TOP_X, P.ARM_MID_X - P.POST_W / 2, (P.AXIS_Y, P.AXIS_Z), P.MODULE * (P.Z_SERVO / 2 + 1) + P.RUN) & box(-BIG, BIG, -BIG, BIG, zf, BIG)
    t -= servo_room()
    for i, (x, yz) in enumerate(plate_screws()):
        t -= bore((x, *P.plate(yz[1], seat_depth(i))), P.PLATE_IN)
    for x, y, z in lid_screws():
        t -= bore((x, y, top), DOWN, P.BORE_LONG if z == P.PAD_TOP else P.BORE_EXTRA)
    for x, y in P.DECK_SCREWS:
        t -= bore((x, y, P.DECK_Z), DOWN)
    for _, y, z in panel_screws(1):
        t -= both(bore((P.TUB_X, y, z), (-1, 0, 0)))
    ex = P.SERVO_X + P.EAR_X0
    for yz in servo_screws():
        t -= x_rod(ex - P.EAR_POST - 1, ex + 1, yz, P.TAP_D / 2)
    return t - x_rod(P.ARM_MID_X - P.POST_W, P.ARM_MID_X + P.POST_W, P.HINGE, P.PIN_D / 2 - P.PRESS)


def deck():
    """Inner deck: holds motors and battery down and carries the receiver / speed controller."""
    z0, z1, r = P.DECK_Z, P.DECK_Z + P.DECK_T, P.BOSS_R
    reach, half = P.MOTOR_FACE_X - 1, P.MOTOR_W / 2
    rear = P.WHEEL_Y - half + 1
    d = box(-reach, reach, rear, P.WHEEL_Y + half, z0, z1)
    d += box(-P.DECK_NECK, P.DECK_NECK, rear, P.DECK_SCREWS[2][1] + r, z0, z1)
    for x, y in P.DECK_SCREWS[:2]:
        d += box(x - r, x + r, y - r, rear + 1, z0, z1)
    x, y = P.DECK_SCREWS[3]
    x0, x1 = P.BAT_X - P.BAT_W / 3, P.BAT_X + P.BAT_W / 4
    d += box(x0, x1, rear, y + r, z0, z1) + box(x0, x + r, y - r, y + r, z0, z1)
    d = soften(d, P.FIL)
    for yy in (P.BAT_Y - P.BAT_L / 4, y):          # pads that reach down to the pack
        d += box(x0 + 1, x1 - 1, yy - 1, yy + 1, P.FLOOR_Z + P.BAT_H + P.SNUG, z0 + P.FUSE)
    for x, y in P.DECK_SCREWS:
        d -= rod((x, y, z1), DOWN, P.CLEAR_D / 2, P.DECK_T + 1, back=1)
    return d


# --------------------------------------------------------------------------------------------------------- lid
def hump(shrink=0.0):
    """Right hump: sloping front, outer side and rear; upright inner face."""
    xi, xt, xf = P.HUMP_X
    yr, yrt, yft, yf = P.HUMP_Y
    s = shrink
    low = [(xi, yr + s), (xf - s, yr + s), (xf - s, yf - s), (xi, yf - s)]
    high = [(xi, yrt + s), (xt - s, yrt + s), (xt - s, yft - s), (xi, yft - s)]
    faces = [bd.Pos(0, 0, z) * bd.make_face(bd.Polyline(*q, close=True)) for q, z in ((low, P.TUB_TOP), (high, P.HUMP_Z))]
    return bd.loft(faces, ruled=True)


def lid():
    z0, z1, t = P.TUB_TOP, P.TUB_TOP + P.LID_T, P.HUMP_T
    xi, r, roof = P.HUMP_X[0], P.BOSS_R, P.HUMP_Z - P.HUMP_T
    px, py = P.LID_SCREW
    solid = hull(z0, z1, P.LID_FRONT_Y) - box(-xi, xi, -BIG, BIG, 0, BIG)
    solid += both(hump() + box(px - r - P.FUSE, P.TUB_X, py - r - 1, P.LID_FRONT_Y, z0, P.PAD_TOP))
    hollow = hump(t) - box(0, BIG, -BIG, BIG, roof, BIG)
    solid -= both(hollow + box(xi - 1, xi + 1, P.HUMP_Y[1] + t, P.HUMP_Y[2] - t, z0 - 1, roof))
    # strip under the arm joins the two halves and is the arm's rest
    y0, y1, b0, b1 = P.BRIDGE
    join = box(-xi, xi, y0, y1, b0, b1) + both(box(xi - t, xi, y0, y1, b0, z1) + box(xi - P.FUSE, xi + t, y0, y1, z0, z1))
    join += box(P.ARM_MID_X - P.REST_W, P.ARM_MID_X + P.REST_W, y0, y1, b1 - P.FUSE, P.CHEEK_LOW - P.SNUG)
    solid += join & plan(outline(), 0, BIG)
    solid = soften(solid, P.FIL)
    for x, y, z in lid_screws():
        solid -= rod((x, y, z), DOWN, P.CLEAR_D / 2, BIG / 4, back=BIG / 4)
    return solid


# ------------------------------------------------------------------------------------------------- front plate
def plate(barbs=False):
    (xb, _, zb), (xt, _, zt) = P.PLATE_BOT, P.PLATE_TOP
    thick = P.PLATE_T / math.sin(P.SLOPE)
    (yb, _), (yt, _) = P.plate(zb), P.plate(zt)
    band = prism([(yb, zb), (yt, zt), (yt - thick, zt), (yb - thick, zb)], -BIG, BIG)
    wt, wb, zn = P.NOTCH
    right = [(xb, zb), (xt, zt), (wt, zt), (wb, zn)]
    front = bd.Plane.XZ * bd.make_face(bd.Polyline(*right, *[(-x, z) for x, z in reversed(right)], close=True))
    p = band & bd.extrude(front, amount=BIG, both=True)
    if barbs:
        t = P.BARB_T / 2 + P.SNUG
        p -= both(box(P.BARB_X - t, P.BARB_X + t, 0, BIG, -1, P.BARB_SLOT_Z))
        pads = [(q, P.BOSS_R - P.GAP) for q in plate_screws()[1::2]]    # stand-offs take the place of the comb sheet
    else:
        w = P.TINE_W / 2 + P.GAP
        for x in P.TINE_X:
            p -= both(box(x - w, x + w, 0, BIG, -1, P.TINE_SLOT_Z))
        pads = []
    for (x, (_, z)), r in pads:
        p += rod((x, *P.plate(z, P.PLATE_T - P.FUSE)), P.PLATE_IN, r, P.COMB_T + P.FUSE)
    for x, yz in plate_screws():
        p -= rod((x, *yz), P.PLATE_IN, P.CLEAR_D / 2, P.STACK + 1, back=1)
    return p


def sheet(points, t, line_r, side_ref):
    """Bent sheet profile: polyline along one face with bends of radius line_r, thickness t towards side_ref."""
    line = bd.Polyline(*points)
    knees = line.vertices().sort_by(lambda v: min((bd.Vector(v) - bd.Vector(*p)).length for p in points[1:-1]))[:len(points) - 2]
    line = bd.fillet(knees, line_r)
    faces = [bd.make_face(bd.offset(line, t, side=s)) for s in (bd.Side.LEFT, bd.Side.RIGHT)]
    return min(faces, key=lambda f: (f.center() - bd.Vector(*side_ref)).length)


def comb():
    """Clear polycarbonate fork sheet: a band clamped behind the plate, folded out into four tines."""
    top, foot = P.plate(P.COMB_TOP_Z, P.PLATE_T), P.plate(0, P.PLATE_T)
    tip = (P.TINE_TIP_Y, P.TINE_TIP_Z + P.COMB_T)
    # knee: the tine's top line, drawn back from the tip, meets the back of the plate
    slope, tine = math.tan(P.SLOPE), math.tan(P.TINE_A)
    y = (foot[1] + slope * foot[0] - tip[1] - tine * tip[0]) / (slope - tine)
    knee = (y, tip[1] + tine * (tip[0] - y))
    face = sheet([(0, *top), (0, *knee), (0, *tip)], P.COMB_T, P.BEND_R, (0, 0, 0))
    solid = bd.extrude(face, amount=BIG / 2, dir=(1, 0, 0), both=True)
    half, edge = P.TINE_X[1] + P.TINE_W / 2 - P.FUSE, knee[0] - P.BAND_BACK
    band = edge - P.COMB_BAND * math.cos(P.SLOPE)
    sk = bd.Pos(0, (edge + band) / 2) * bd.Rectangle(2 * half, edge - band)
    for x in (*P.TINE_X, *(-a for a in P.TINE_X)):
        sk += bd.Pos(x, band + 1) * bd.Rectangle(P.TINE_W - 2 * P.SNUG, BIG, align=(C, LOW))
    for s in (1, -1):
        sk += bd.Pos(s * P.PLATE_SCREWS[1][0], band + 1) * bd.Rectangle(P.COMB_TAB_W, BIG, align=(C, bd.Align.MAX))
    corners = [v for v in sk.vertices() if min(abs(v.Y - edge), abs(v.Y - band)) < P.SNUG and abs(v.X) < half - 1]
    solid &= bd.extrude(bd.fillet(corners, P.COMB_FIL), amount=BIG, both=True)
    for x, yz in plate_screws()[1::2]:
        solid -= rod((x, *yz), P.PLATE_IN, P.CLEAR_D / 2, P.STACK + 1, back=1)
    return solid


# param: organic barb outline read off photo aws76 through the solved camera (y, z)
def barb_outline():
    return [(55.4, 0.3), (85.6, 0.3), (86.3, 1.2), (74.9, 7.4), (73.1, 6.7), (73.1, 2.9), (55.6, 4.9)]


def barb(side):
    """Grey barbed fork: tang behind the plate, web in the slot, arm along the floor with its barb."""
    t, slot, back = P.BARB_T / 2, P.BARB_SLOT_Z - P.GAP, P.PLATE_T + 1
    low, high = barb_outline()[0], barb_outline()[-1]
    x0, x1 = P.BARB_X - t, P.BARB_X + t
    foot = P.BARB_FOOT_Z
    b = prism(barb_outline(), x0, x1) + tang()
    b += prism([P.plate(slot), P.plate(high[1] + 1), high, low, P.plate(foot), P.plate(foot, back), P.plate(slot, back)], x0, x1)
    b = soften(b, P.BARB_FIL)
    return b if side > 0 else bd.mirror(b, bd.Plane.YZ)


# --------------------------------------------------------------------------------------------------- side panels
def panel(side):
    """1.5 mm clear polycarbonate, folded in by 45 degrees at the rear corner."""
    x, y, f = P.PANEL_X, P.PANEL_CORNER_Y, P.PANEL_FOLD
    face = sheet([(x, P.PLATE_BOT[1]), (x, y), (x - f, y - f)], P.PANEL_T, P.BEND_R + P.PANEL_T, (0, 0, 0))
    s = bd.Pos(0, 0, P.PANEL_BOT) * bd.extrude(face, amount=P.PANEL_TOP - P.PANEL_BOT, dir=(0, 0, 1))
    # front edge runs down the back of the front plate; upper corner cut off (photo aws72)
    d = P.STACK + P.SNUG
    s &= prism([P.plate(-1, d), P.plate(P.PANEL_CHAMFER_Z, d), (P.PANEL_CHAMFER_Y, P.PANEL_TOP), (-BIG, P.PANEL_TOP), (-BIG, -1)], 0, BIG)
    for at in panel_screws(1):
        s -= rod(at, (-1, 0, 0), P.CLEAR_D / 2, P.PANEL_T + 1, back=1)
    return s if side > 0 else bd.mirror(s, bd.Plane.YZ)


# ----------------------------------------------------------------------------------------------------------- arm
def mesh_deg():
    """Angle (degrees, y to z) from the arm pivot to the servo axis."""
    return math.degrees(math.atan2(P.AXIS_Z - P.HINGE[1], P.AXIS_Y - P.HINGE[0]))


def x_gear(z, x0, x1, yz, turn, gap=False):
    """Spur gear on an X axis with a tooth (or a gap) pointing at `turn` degrees in the y-z plane."""
    g = gears.spur(P.MODULE, z, x1 - x0, backlash=P.BACKLASH, gap=gap)
    here = bd.Plane(origin=((x0 + x1) / 2, *yz), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    return here * bd.Rot(0, 0, turn) * g


def servo_gear():
    """Sector on the servo spline: only the teeth that meet the arm are there, so it clears the floor."""
    (x0, x1), yz, up = P.SECTOR_X, (P.AXIS_Y, P.AXIS_Z), mesh_deg() + 180
    n, (d0, d1) = P.Z_SERVO, P.SECTOR_DEG
    turns = [math.radians(up + d0 + (d1 - d0) * i / n) for i in range(n + 1)]
    fan = prism([yz] + [(yz[0] + P.FAN_R * math.cos(a), yz[1] + P.FAN_R * math.sin(a)) for a in turns], x0, x1)
    g = (x_gear(n, x0, x1, yz, up) & fan) + x_rod(x0, x1, yz, P.HUB_R)
    g += x_rod(P.SERVO_TOP_X + P.SHAFT_FIT, x0 + P.FUSE, yz, P.HUB_R)
    g -= x_rod(x1 - P.HEAD_SINK, x1 + 1, yz, P.BTN_D / 2 + P.HEAD_ROOM / 2)
    return g - x_rod(P.SERVO_TOP_X - 1, x1 + 1, yz, P.CLEAR_D / 2)


def arm():
    (hy, hz), (my, _), (ry, _), x, k = P.HINGE, P.MID, P.REAR, P.ARM_X, P.KNUCKLE_R
    a = prism([(hy, hz + k - P.SNUG), (hy - k, P.ARM_TOP), (my + P.MID_R, P.ARM_TOP), (my, P.CHEEK_TOP), (ry, P.CHEEK_TOP),
               (ry, P.CHEEK_LOW), (my, P.CHEEK_LOW), (my + P.MID_R, P.ARM_LOW), (hy - k, P.ARM_LOW), (hy, hz - P.WEB)], -x, x)
    a += x_rod(-x, x, P.MID, P.MID_R) + x_rod(-x, x, P.REAR, P.REAR_R) + x_rod(-x, x, P.HINGE, k)
    w = P.POST_W / 2 + P.SIDE_PLAY
    a -= x_rod(-w, w, P.HINGE, k + P.RUN)
    a -= box(-P.SLOT_W / 2, P.SLOT_W / 2, -BIG, P.SLOT_Y, 0, BIG)
    # the gear side: root circle only ahead of the beam, and room for the sector's teeth under it
    tips = P.MODULE * (P.Z_SERVO / 2 + 1) + P.GAP
    root = P.MODULE * (P.Z_ARM / 2 - gears.DEDENDUM)
    a -= x_rod(-x - 1, -w + P.SNUG, (P.AXIS_Y, P.AXIS_Z), tips) - x_rod(-x - 1, 0, P.HINGE, root)
    a -= box(-x - 1, -w + P.SNUG, hy - P.GEAR_FACE, hy + BIG, 0, BIG) - x_rod(-x - 1, 0, P.HINGE, root)
    a = soften(a, P.FIL)
    a += x_gear(P.Z_ARM, -x, -w, P.HINGE, mesh_deg(), gap=True)
    a -= x_rod(-x - 1, x + 1, P.HINGE, P.PIN_D / 2 + P.PIN_PLAY)
    for yz in (P.MID, P.REAR):
        a -= x_rod(0, x + 1, yz, P.CLEAR_D / 2) + x_rod(-x - 1, 0, yz, P.BORE_D / 2)
    return bd.Pos(P.ARM_MID_X, 0, 0) * a


# param: organic shark fin read off photos aws72 / aws74 through the solved cameras (y, z)
def blade():
    """Fin blade: clear polycarbonate (aws72 / aws74) or a blue print (aws76), same outline."""
    back = [(-28.2, 40.4), (-31.6, 38.9), (-34.4, 35.2), (-35.4, 30.5), (-34.6, 25.5), (-31.4, 21.6)]
    front = [(-24.0, 24.2), (-0.2, 24.2), (-0.2, 26.6), (-3.6, 28.2), (-9.0, 27.0), (-13.5, 28.3), (-20.0, 27.6), (-25.4, 28.6), (-26.6, 40.2)]
    wire = bd.Spline(*[(0, *p) for p in back]) + bd.Polyline((0, *back[-1]), *[(0, *p) for p in front], (0, *back[0]))
    face = bd.make_face(wire)
    dips = [front[i] for i in (0, 4, 6, 7)]
    bends = [v for v in face.vertices() if any((bd.Vector(v) - bd.Vector(0, *q)).length < P.SNUG for q in dips)]
    face = bd.fillet(bends, P.FIL)
    b = bd.extrude(face, amount=P.BLADE_T / 2, dir=(1, 0, 0), both=True)
    for yz in (P.MID, P.REAR):
        b -= x_rod(-P.BLADE_T, P.BLADE_T, yz, P.CLEAR_D / 2)
    return bd.Pos(P.ARM_MID_X, 0, 0) * b


def pin():
    return x_rod(*P.PIN_X, P.HINGE, P.PIN_D / 2)


# ------------------------------------------------------------------------------------------------------- wheels
def wheel(side):
    """One-piece TPU wheel, D-bore on the 3 mm shaft."""
    r, d = P.WHEEL_D / 2, P.SHAFT_D
    sk = bd.Circle(r) - bd.PolarLocations(r, P.TEETH) * bd.Rectangle(P.TOOTH_GAP, P.TOOTH_D)
    sk -= bd.PolarLocations(P.WHEEL_HOLE_PCR, P.WHEEL_HOLES) * bd.Circle(P.WHEEL_HOLE_R)
    sk -= bd.Circle(d / 2 + P.SHAFT_FIT) & bd.Pos(0, -P.SHAFT_FLAT) * bd.Rectangle(2 * d, d)
    return bd.Pos(side * P.WHEEL_X - P.WHEEL_W / 2, P.WHEEL_Y, P.AXLE_Z) * bd.extrude(bd.Plane.YZ * sk, amount=P.WHEEL_W)


PARTS = {
    "tub": tub, "deck": deck, "lid": lid, "plate": plate, "plate_barb": lambda: plate(True), "comb": comb,
    "barb_r": lambda: barb(1), "barb_l": lambda: barb(-1), "panel_r": lambda: panel(1), "panel_l": lambda: panel(-1),
    "arm": arm, "blade": blade, "pin": pin, "servo_gear": servo_gear,
    "wheel_r": lambda: wheel(1), "wheel_l": lambda: wheel(-1),
}
