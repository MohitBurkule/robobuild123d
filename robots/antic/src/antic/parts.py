"""AntiC manufactured parts, built in world coordinates at rest."""
import math

import build123d as bd

from robot.cad.gears import spur

from . import params as P
from .soften import soften

BIG = 200.0


# ------------------------------------------------------------------------------------------------------- helpers
def prism(yz, x0, x1):
    face = bd.make_face(bd.Polyline(*[(0, y, z) for y, z in yz], close=True))
    return bd.Pos(x0, 0, 0) * bd.extrude(face, amount=x1 - x0, dir=(1, 0, 0))


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def both(part):
    return part + bd.mirror(part, bd.Plane.YZ)


def rod(p, d, r, length, back=0.0):
    d = bd.Vector(*d).normalized()
    return bd.extrude(bd.Plane(origin=bd.Vector(*p) - d * back, z_dir=d) * bd.Circle(r), amount=length + back)


def x_rod(x0, x1, y, z, r):
    return rod((x0, y, z), (1, 0, 0), r, x1 - x0)


def blind(p, d, depth=P.INSERT_L + 0.8, r=P.INSERT_BORE / 2):
    """Insert bore open at p, its blind end a ball so that it is no notch."""
    d = bd.Vector(*d).normalized()
    end = bd.Vector(*p) + d * (depth - r)
    return rod(p, d, r, depth - r, back=1.0) + bd.Pos(*end) * bd.Sphere(r)


def under(v):
    """Everything above the sloping plane at height v of the flipper frame."""
    return prism([P.slope(-BIG, v), P.slope(BIG, v), P.slope(BIG, BIG), P.slope(-BIG, BIG)], -BIG, BIG)


def sheet(xu, v0, v1):
    """Flat part of the flipper frame: outline [(x, u)] between heights v0 and v1."""
    y, z = P.slope(0, v0)
    plane = bd.Plane(origin=(0, y, z), x_dir=(1, 0, 0), z_dir=(0, P.S, P.C))
    return bd.extrude(plane * bd.make_face(bd.Polyline(*[(x, u) for x, u in xu], close=True)), amount=v1 - v0)


def mirrored(pts):
    """Outline closed by the mirror image of its right half."""
    return pts + [(-x, u) for x, u in reversed(pts)]


DOWN = (0.0, -P.S, -P.C)           # into the flipper sheets
FLAP_LEN = math.dist(P.FLAP_TOP, P.FLAP_BOT)
FLAP_D = tuple((b - a) / FLAP_LEN for a, b in zip(P.FLAP_TOP, P.FLAP_BOT))
FLAP_IN = (0.0, -FLAP_D[1], FLAP_D[0])  # from outside into the robot


def flap_pt(z, depth=0.0):
    """(y, z) on the flap's outer face, moved `depth` inwards."""
    k = (z - P.FLAP_TOP[1]) / FLAP_D[1]
    return P.FLAP_TOP[0] + k * FLAP_D[0] + depth * FLAP_IN[1], z + depth * FLAP_IN[2]


# --------------------------------------------------------------------------------------------------- screw tables
def plate_screws():
    return [(s * P.SCREW_X, u) for s in (1, -1) for u in P.SCREWS_PLATE]


def tip_screws():
    return [(s * P.SCREW_X, P.SCREW_TIP) for s in (1, -1)]


def flap_screws():
    return [(s * P.FLAP_SCREW_X, z) for s in (1, -1) for z in P.FLAP_SCREWS]


# --------------------------------------------------------------------------------------------------------- tub
def ring_wall():
    """Inner side wall: hugs the tank end, carries the fill valve in a lobe, axles and motor face below."""
    x0, x1 = P.WALL_X - P.WALL_T, P.WALL_X
    w = box(x0, x1, P.TUB_Y0, P.POD_Y0 + P.POD_WALL, P.BELLY, P.FOOT_Z)
    w += x_rod(x0, x1, P.TANK_Y, P.TANK_Z, P.TANK_R + 0.4) + x_rod(x0, x1, P.FILL_Y, P.FILL_Z, P.FILL_LOBE)
    w += prism([(P.TANK_Y, P.FOOT_Z - 1), (P.TANK_Y, P.TANK_Z + P.TANK_R - 1), (P.FILL_Y, P.FILL_Z + P.FILL_LOBE - 1.2),
                (P.FILL_Y + P.FILL_LOBE, P.FILL_Z), (P.FILL_Y + P.FILL_LOBE, P.FOOT_Z - 1)], x0, x1)
    # collar that centres the tank end
    collar = x_rod(P.TANK_L / 2 + 0.15, x0 + P.FUSE, P.TANK_Y, P.TANK_Z, P.TANK_HOLE + 1.6)
    w += collar
    w -= x_rod(P.TANK_L / 2 - 1, x1 + 1, P.TANK_Y, P.TANK_Z, P.TANK_HOLE)
    return w


def tub():
    f0, f1 = P.BELLY, P.FLOOR
    t = box(-P.WALL_X, P.WALL_X, P.TUB_Y0, P.POD_Y0 + 1, f0, f1) + box(-P.POD_X, P.POD_X, P.POD_Y0, P.NOSE_Y, f0, f1)
    t += box(-P.WALL_X, P.WALL_X, P.TUB_Y0, P.TUB_Y0 + P.WALL, f0, P.FOOT_Z)
    t += both(ring_wall())
    # front pods behind the rails
    t += both(box(P.POD_X - P.POD_WALL, P.POD_X, P.POD_Y0, P.NOSE_Y, f0, BIG / 4)
              + box(P.WALL_X - P.WALL_T, P.POD_X, P.POD_Y0, P.POD_Y0 + P.WALL, f0, BIG / 4)) - under(P.UNDER)
    # motor cradles
    m0, m1 = P.WALL_X - P.WALL_T - P.MOTOR_L, P.WALL_X - P.WALL_T + 1
    y0, y1 = P.FRONT_Y - P.MOTOR_W / 2 - P.FIT, P.FRONT_Y + P.MOTOR_W / 2 + P.FIT
    seat = P.AXLE_Z - P.MOTOR_H / 2 - 0.1
    cradle = box(m1 - 10, m1, y0 - 1, y1 + P.WALL, f0, P.AXLE_Z) + box(m0 + 1, m0 + 3.5, y0 - 1, y1 + P.WALL, f0, P.AXLE_Z - 2)
    cradle += box(m0 + 1, m1, y1, y1 + P.WALL, f0, P.AXLE_Z)
    cradle += box(P.POST_X0, P.POST_X1, y1, P.POST_Y1, f0, P.POST_Z)
    t += both(cradle)
    motor = box(m0 - 1, P.WALL_X - P.WALL_T, y0, y1, seat, BIG / 4)
    clear = box(-P.WALL_X + P.WALL_T, P.WALL_X - P.WALL_T, y0, y1, P.FOOT_Z, BIG / 4)
    t -= both(motor) + clear
    # floor windows
    t -= both(box(6.0, 22.0, -26.0, -6.5, 0, f1 + 1)) + box(-9.0, 9.0, 30.0, 40.0, 0, f1 + 1)
    # fences round the electronics
    t += fence(P.ESC_X, P.ESC_Y, P.ESC) + fence(P.SWITCH_X, P.SWITCH_Y, P.SWITCH) + fence(P.VALVE_X, P.VALVE_Y, P.VALVE)
    t -= under(P.UNDER) & box(-BIG, BIG, P.POD_Y0, BIG, 0, BIG)
    t = soften(t, P.FIL)
    # bores
    b = x_rod(P.WALL_X - 5, P.WALL_X + 1, P.FRONT_Y, P.AXLE_Z, P.MOTOR_BOSS_R + 0.3)
    b += x_rod(P.WALL_X - 5, P.WALL_X + 1, P.FILL_Y, P.FILL_Z, P.FILL_R + 0.1)
    for y in (P.IDLER_Y, P.REAR_Y):
        b += x_rod(P.WALL_X - 5, P.WALL_X + 1, y, P.AXLE_Z, P.INSERT_BORE / 2)
    for y, z in P.RAIL_POD_SCREWS:
        b += x_rod(P.POD_X - 5, P.POD_X + 1, y, z, P.INSERT_BORE / 2)
    b += blind((P.POST_X, P.POST_Y, P.POST_Z), (0, 0, -1), 6.0)
    b += rod((P.REAR_SCREW_X, P.TUB_Y0, P.REAR_SCREW_Z), (0, 1, 0), P.M2_CLEAR / 2, 4, back=1)
    t -= bd.mirror(b, bd.Plane.YZ) + b
    t -= box(P.SWITCH_X - 3.0, P.SWITCH_X + 3.0, P.SWITCH_Y - 1.0, P.SWITCH_Y + 1.0, 0, f1 + 1)
    return t


def fence(x, y, size):
    """Four corner posts of a low frame on the floor round a flat component."""
    a, b = size[0] / 2 + P.FIT, size[1] / 2 + P.FIT
    k = P.FENCE_T
    frame = box(x - a - k, x + a + k, y - b - k, y + b + k, P.BELLY + 0.5, P.FLOOR + P.FENCE_H) - box(x - a, x + a, y - b, y + b, 0, BIG)
    keep = box(x - a * 0.5, x + a * 0.5, -BIG, BIG, 0, BIG) + box(-BIG, BIG, y - b * 0.4, y + b * 0.4, 0, BIG)
    return frame & keep


# --------------------------------------------------------------------------------------------------------- deck
def deck():
    c0, c1 = P.CHEEK_X0, P.CHEEK_X1
    y0 = P.DECK_Y0
    lip = P.slope(9.0, -P.PLATE_T - 1.0)
    cheek = [(y0, P.DECK_Z), (P.HINGE_Y + 3.2, P.DECK_Z), P.slope(1.0, -P.PLATE_T - 1.0), lip, (11.0, 26.0), (15.0, P.POST_Z), (0.0, P.POST_Z),
             (-3.2, 21.0), (-4.2, 29.0), (-9.0, 33.0), (y0, 33.0)]
    d = both(prism(cheek, c0, c1))
    d += box(-c1, c1, y0, y0 + P.WALL, 5.0, P.DECK_Z)
    d -= box(-9.0, 9.0, y0 - 1, y0 + 5, P.FOOT_Z + 3, 30.0)
    # battery ledges and front bar
    d += both(box(10.0, c0 + 1, y0, y0 + 6.5, P.BAT_Z - 2.0, P.BAT_Z))
    d += box(-c0 - 1, c0 + 1, P.BAT_Y + P.BAT[1] / 2 - 1.5, P.BAT_Y + P.BAT[1] / 2 + 0.6, P.BAT_Z - 1.0, P.BAT_Z + 1.0)
    d += both(box(P.BAT[0] / 2 + P.FIT, c0 + 1, y0, y0 + 6, P.BAT_Z - 1, P.BAT_Z + 5))
    # rear feet with the screws into the tub's back wall
    d += both(box(P.REAR_SCREW_X - 3.2, P.REAR_SCREW_X + 3.2, y0, y0 + P.INSERT_L + 1.4, P.FLOOR + 0.3, P.REAR_SCREW_Z + 3.2))
    # beam and ears that hold the ram's clevis
    py, pz = P.ram(-P.RAM_PIN)
    d += box(-c0 - 1, c0 + 1, -1.8, 0.8, P.FOOT_Z + 4.0, 29.5)
    d += box(-P.EAR_NUT, P.EAR_HEAD, 0.0, py + 2.6, pz - 3.2, pz + 3.2) - box(-P.EAR_X0, P.EAR_X0, 0.8, BIG, 0, BIG)
    # feet over the motors, stops behind the motor cans
    z0, z1 = P.FOOT_Z, P.FOOT_Z + P.FOOT_T
    m0 = P.MOTOR_X - P.MOTOR_FACE - 0.15
    d += both(box(c0, P.POST_X1, 0.0, P.POST_Y1 - 0.4, z0, z1) + box(m0 - 1.6, c0 + 1, P.FRONT_Y - 2.2, P.FRONT_Y + 2.2, z0, z1)
              + box(m0 - 1.6, m0, P.FRONT_Y - 1.7, P.FRONT_Y + 1.7, P.AXLE_Z - 2.0, z1))
    # gussets that carry the flap
    top, low = flap_pt(37.0, P.FLAP_T), flap_pt(22.0, P.FLAP_T)
    d += both(prism([(y0 + 1, 38.0), top, low, (y0 + 1, 17.0)], P.FLAP_SCREW_X - 3.0, P.FLAP_SCREW_X + 3.0))
    d = soften(d, P.FIL)
    d -= x_rod(-BIG, BIG, P.HINGE_Y, P.HINGE_Z, P.PIN_D / 2 - 0.02)
    d -= rod((BIG, py, pz), (-1, 0, 0), 2.3, BIG - P.EAR_HEAD) + rod((P.EAR_HEAD + 1, py, pz), (-1, 0, 0), P.M2_CLEAR / 2, P.EAR_HEAD + 1)
    d -= rod((-P.EAR_NUT - 1, py, pz), (1, 0, 0), P.INSERT_BORE / 2, P.EAR_NUT)
    for s in (1, -1):
        d -= rod((s * P.POST_X, P.POST_Y, P.POST_Z - 1), (0, 0, 1), P.M2_CLEAR / 2, 5)
        d -= blind((s * P.REAR_SCREW_X, y0, P.REAR_SCREW_Z), (0, 1, 0))
    for x, z in flap_screws():
        d -= blind((x, *flap_pt(z, P.FLAP_T)), FLAP_IN)
    return d


def flap():
    pl = bd.Plane(origin=(0, *flap_pt(P.FLAP_TOP[1])), x_dir=(1, 0, 0), z_dir=FLAP_IN)
    up = pl.y_dir.Z
    pts = [(x, (z - P.FLAP_TOP[1]) / -FLAP_D[1] * (1 if up > 0 else -1)) for x, z in P.FLAP]
    f = bd.extrude(pl * bd.make_face(bd.Polyline(*mirrored(pts), close=True)), amount=P.FLAP_T)
    for x, z in flap_screws():
        f -= rod((x, *flap_pt(z)), FLAP_IN, P.M2_CLEAR / 2, 5, back=2)
    return f


# ------------------------------------------------------------------------------------------------------ flipper
def plate():
    rear, front, notch = P.PLATE
    p = sheet(mirrored([rear, front, notch]), -P.PLATE_T, 0.0)
    for x, u in plate_screws():
        p -= rod((x, *P.slope(u)), DOWN, P.M2_CLEAR / 2, 5, back=2)
    return p


def tip():
    """Titanium front plate; it laps under the black plate."""
    _, front, notch = P.PLATE
    pts = [(notch[0] - 2, notch[1] - P.TIP_LAP), (front[0], front[1] - P.TIP_LAP), (P.TIP_W, P.TIP_U1)]
    t = sheet(mirrored(pts), -P.PLATE_T - P.TIP_T, -P.PLATE_T)
    for x, u in tip_screws():
        t -= rod((x, *P.slope(u)), DOWN, P.M2_CLEAR / 2, 5, back=2)
    return t


def skirt():
    """1 mm UHMW sheet, bent once, dragging on the floor in front."""
    v = -P.PLATE_T - P.TIP_T
    start = P.slope(P.SKIRT_U0, v)
    u_bend = (P.TOP_Z + v * P.C - P.SKIRT_BEND_Z) / P.S
    knee = P.slope(u_bend, v)
    end = (P.SKIRT_Y1, P.SKIRT_LIFT + P.SKIRT_T)
    line = bd.Polyline(*[(0, *p) for p in (start, knee, end)])
    line = bd.fillet(line.vertices().sort_by(bd.Axis.Y)[1:2], P.SKIRT_R)
    lower = bd.offset(line, P.SKIRT_T, side=bd.Side.RIGHT, closed=True)
    face = bd.make_face(lower.edges())
    if (face.center().Z > (start[1] + end[1]) / 2 + 3):
        face = bd.make_face(bd.offset(line, P.SKIRT_T, side=bd.Side.LEFT, closed=True).edges())
    s = bd.Pos(-P.SKIRT_W, 0, 0) * bd.extrude(face, amount=2 * P.SKIRT_W, dir=(1, 0, 0))
    for x, u in tip_screws():
        s -= rod((x, *P.slope(u)), DOWN, P.M2_CLEAR / 2, 6, back=2)
    return s


def arms():
    """Two hinge arms joined by the cross bar the ram's rod pushes on."""
    v1, v2 = -P.PLATE_T, -P.PLATE_T - P.TIP_T
    v3 = v2 - P.SKIRT_T
    u1 = P.PLATE[2][1] - P.TIP_LAP - 0.4
    u2 = P.SKIRT_U0 - 0.4
    low = v3 - P.ARM_T + 1.0
    side = [P.slope(2.0, v1), P.slope(u1, v1), P.slope(u1, v2), P.slope(u2, v2), P.slope(u2, v3), P.slope(P.ARM_U1, v3), P.slope(P.ARM_U1, low),
            P.slope(4.0, low)]
    a = prism(side, P.ARM_X0, P.ARM_X1) + x_rod(P.ARM_X0, P.ARM_X1, P.HINGE_Y, P.HINGE_Z, P.EYE_R)
    e = P.EYE_R * 0.98
    a += prism([(P.HINGE_Y + e * P.S, P.HINGE_Z + e * P.C), P.slope(3.0, v1), P.slope(5.0, low), (P.HINGE_Y - e * P.S, P.HINGE_Z - e * P.C)], P.ARM_X0, P.ARM_X1)
    y0 = P.ROD_Y + 0.1
    top = P.slope((y0 - P.TOP_Y) / P.C + 3.0, v2)[1]
    bar = box(-P.ARM_X0 - 1, P.ARM_X0 + 1, y0, y0 + 3.0, P.ROD_Z - 2.0, top + 4) - under(v2)
    a = soften(both(a) + bar, P.FIL)
    a -= x_rod(-BIG, BIG, P.HINGE_Y, P.HINGE_Z, P.PIN_D / 2 + 0.1)
    for x, u in plate_screws():
        a -= blind((x, *P.slope(u, v1)), DOWN)
    for x, u in tip_screws():
        a -= blind((x, *P.slope(u, v3)), DOWN, P.INSERT_L + 0.3)
    return a


def hinge_pin():
    return x_rod(-P.CHEEK_X1, P.CHEEK_X1, P.HINGE_Y, P.HINGE_Z, P.PIN_D / 2)


# -------------------------------------------------------------------------------------------------------- drive
def _gear(z, y, gap=False):
    g = spur(P.MODULE, z, P.GEAR_W, gap=gap)
    return bd.Plane(origin=((P.GEAR_X0 + P.GEAR_X1) / 2, y, P.AXLE_Z), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * g


def hub(y, driven):
    """Wheel hub and its gear in one print, dished on the outside like the real one."""
    z = P.AXLE_Z
    h = _gear(P.HUB_Z, y) + x_rod(P.GEAR_X1 - P.FUSE, P.TYRE_X1, y, z, P.HUB_R)
    h -= x_rod(P.GEAR_X1 + P.HUB_WEB, P.TYRE_X1 + 1, y, z, P.HUB_R - P.HUB_RIM)
    end = P.WALL_X - P.WALL_T + 9.5 if driven else P.RAIL_X - 0.4
    h += x_rod(P.GEAR_X1, end, y, z, 3.2)
    if driven:
        bore = x_rod(P.GEAR_X0 - 1, end + 1, y, z, P.SHAFT_R) - box(0, BIG, y - 3, y + 3, z + P.SHAFT_FLAT, z + 5)
    else:
        bore = x_rod(P.GEAR_X0 - 1, end + 1, y, z, P.AXLE_D / 2 + 0.1)
    return h - bore


def tyre(y):
    """Saw-tooth ribbed TPU tyre."""
    n, r = P.RIBS, P.WHEEL_R
    pts = []
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 0.6) / n
        pts += [(y + r * math.cos(a), P.AXLE_Z + r * math.sin(a)), (y + (r - P.RIB_H) * math.cos(b), P.AXLE_Z + (r - P.RIB_H) * math.sin(b))]
    return prism(pts, P.GEAR_X1 + 0.1, P.TYRE_X1) - x_rod(0, BIG, y, P.AXLE_Z, P.HUB_R)


def idler():
    y = P.IDLER_Y
    g = _gear(P.IDLER_Z, y, gap=True) + x_rod(P.GEAR_X0, P.RAIL_X - 0.4, y, P.AXLE_Z, 3.0)
    return g - x_rod(0, BIG, y, P.AXLE_Z, P.AXLE_D / 2 + 0.1)


def axle(y):
    return x_rod(P.WALL_X, P.RAIL_X, y, P.AXLE_Z, P.AXLE_D / 2) - x_rod(0, BIG, y, P.AXLE_Z, P.AXLE_ID / 2)


def rail():
    r = prism(P.RAIL, P.RAIL_X, P.RAIL_X + P.RAIL_T)
    for y, z in rail_screws():
        r -= x_rod(P.RAIL_X - 1, P.RAIL_X + 3, y, z, P.M2_CLEAR / 2)
    return r


def rail_screws():
    return [(P.REAR_Y, P.AXLE_Z), (P.IDLER_Y, P.AXLE_Z)] + P.RAIL_POD_SCREWS


SIDED = {"rail": rail, "idler": idler, "axle_rear": lambda: axle(P.REAR_Y), "axle_idler": lambda: axle(P.IDLER_Y),
         "hub_front": lambda: hub(P.FRONT_Y, True), "hub_rear": lambda: hub(P.REAR_Y, False),
         "tyre_front": lambda: tyre(P.FRONT_Y), "tyre_rear": lambda: tyre(P.REAR_Y)}
SINGLE = {"tub": tub, "deck": deck, "flap": flap, "plate": plate, "tip": tip, "skirt": skirt, "arms": arms, "hinge_pin": hinge_pin}


def make(name):
    if name in SINGLE:
        return SINGLE[name]()
    base, side = name.rsplit("_", 1)
    part = SIDED[base]()
    return part if side == "r" else bd.mirror(part, bd.Plane.YZ)
