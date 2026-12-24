"""AntiC manufactured parts, built in world coordinates at rest."""
import math
from functools import partial

import build123d as bd

from robot.cad import rounding
from robot.cad.gears import spur
from robot.cad.parts_lib import both, side_profile as prism, span as box

from . import params as P

soften = partial(rounding.soften, passes=4, shrink=0.025)

BIG = 200.0


# ------------------------------------------------------------------------------------------------------- helpers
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
    x0, x1 = P.WALL_IN, P.WALL_X
    top, lobe = P.TANK_Z + P.RING_R, P.FILL_Y + P.FILL_LOBE
    w = box(x0, x1, P.TUB_Y0, P.POD_Y0 + P.WALL, P.BELLY, P.FOOT_Z)
    w += x_rod(x0, x1, P.TANK_Y, P.TANK_Z, P.RING_R) + x_rod(x0, x1, P.FILL_Y, P.FILL_Z, P.FILL_LOBE)
    low = P.FOOT_Z - 1
    w += prism([(P.TANK_Y, low), (P.TANK_Y, top - 1), (P.FILL_Y, P.FILL_Z + P.FILL_LOBE - 1), (lobe, P.FILL_Z), (lobe, low)], x0, x1)
    return w - x_rod(x0 - 1, x1 + 1, P.TANK_Y, P.TANK_Z, P.TANK_HOLE)


def pod():
    """Hollow block in front of the wheels that the rail and the nose hang on."""
    y1 = P.POD_Y0 + P.WALL
    walls = box(P.POD_X - P.POD_WALL, P.POD_X, P.POD_Y0, P.POD_Y1, P.BELLY, P.TOP_Z) + box(P.WALL_IN, P.POD_X, P.POD_Y0, y1, P.BELLY, P.TOP_Z)
    top = P.TOP_Z + P.UNDER / P.C - (P.POD_Y0 + P.BLUNT - P.TOP_Y) * P.S / P.C
    walls -= under(P.UNDER) + box(0, BIG, 0, BIG, top, BIG)
    return walls + box(P.CREST_X, P.POD_X, P.POD_Y0, y1, P.BELLY, P.CREST_Z)


def esc_screen():
    """Wall behind the ESC (left side only): the pod's rear wall carried inwards to the motor post, up to the flipper sheets."""
    top = P.TOP_Z + P.UNDER / P.C - (P.POD_Y0 + P.BLUNT - P.TOP_Y) * P.S / P.C
    return box(-P.WALL_IN - 1, -P.POST_X0, P.POD_Y0, P.POD_Y0 + P.WALL, P.BELLY, top) - under(P.UNDER)


def cradle():
    """Seat and two cheeks for one motor, and the post its clamp screws to."""
    y0, y1 = (P.FRONT_Y + s * (P.MOTOR_W / 2 + P.MOTOR_GAP) for s in (-1, 1))
    x0, x1, f0, z1 = P.CRADLE_X0, P.CRADLE_X1, P.FLOOR - P.FUSE, P.AXLE_Z
    c = box(x0, x1, P.FRONT_Y - P.SEAT_W / 2, P.FRONT_Y + P.SEAT_W / 2, f0, P.AXLE_Z - P.MOTOR_H / 2 - P.SEAT_GAP)
    c += box(x0, x1, y0 - P.CRADLE_T, y0, f0, z1) + box(x0, x1, y1, y1 + P.CRADLE_T, f0, z1)
    return c + box(P.POST_X0, P.POST_X1, y1, P.POST_Y1, f0, P.FOOT_Z - 2 * P.FUSE)


def saddle():
    """Rib the tank lies in."""
    x0, x1, half, z1 = P.SADDLE
    rib = box(x0, x1, P.TANK_Y - half, P.TANK_Y + half, P.FLOOR - P.FUSE, z1)
    return rib - x_rod(x0 - 1, x1 + 1, P.TANK_Y, P.TANK_Z, P.TANK_R + P.TANK_GAP)


def fence(x, y, size, sides):
    """Low ribs on the floor beside a flat component, on the named sides."""
    a, b, k = size[0] / 2 + P.FENCE_GAP, size[1] / 2 + P.FENCE_GAP, P.FENCE_T
    z = (P.FLOOR - P.FUSE, P.FLOOR + P.FENCE_H)
    p, q = a * P.FENCE_SHARE, b * P.FENCE_SHARE
    rib = {"e": (x + a, x + a + k, y - q, y + q), "w": (x - a - k, x - a, y - q, y + q), "n": (x - p, x + p, y + b, y + b + k), "s": (x - p, x + p, y - b - k, y - b)}
    return bd.Part() + [box(*rib[s], *z) for s in sides]


def floor_plate():
    f0, f1 = P.BELLY, P.FLOOR
    t = box(-P.WALL_X, P.WALL_X, P.TUB_Y0, P.POD_Y0 + 1, f0, f1) + box(-P.POD_X, P.POD_X, P.POD_Y0, P.NOSE_Y, f0, f1)
    return t - both(box(*P.WINDOW, 0, f1 + 1))


def shaft_groove():
    """Groove in the inside of the wall in which the motor shaft's tip rises on its way out."""
    x0, x1, y, r = P.WALL_IN - 1, P.GROOVE, P.FRONT_Y, P.MOTOR_BOSS_R
    ends = [x_rod(x0, x1, y, z, r) for z in (P.AXLE_Z, P.AXLE_Z + P.MOTOR_UP)]
    return box(x0, x1, y - r, y + r, P.AXLE_Z, P.AXLE_Z + P.MOTOR_UP) + ends


def tub_bores():
    """Insert bores, screw holes and shaft holes of the right half."""
    out = P.WALL_X + 1
    b = x_rod(P.WALL_IN - 1, out, P.FRONT_Y, P.AXLE_Z, P.MOTOR_BOSS_R) + x_rod(P.WALL_IN - 1, out, P.FILL_Y, P.FILL_Z, P.FILL_R + P.FILL_GAP)
    for y in (P.IDLER_Y, P.REAR_Y):
        b += x_rod(P.WALL_IN - 1, out, y, P.AXLE_Z, P.INSERT_BORE / 2)
    for y, z in P.RAIL_POD_SCREWS:
        b += x_rod(P.POD_X - P.POD_WALL - 1, P.POD_X + 1, y, z, P.INSERT_BORE / 2)
    b += blind((P.POST_X, P.POST_Y, P.FOOT_Z), (0, 0, -1), P.POST_BORE)
    return b + rod((P.REAR_SCREW_X, P.TUB_Y0, P.REAR_SCREW_Z), (0, 1, 0), P.M2_CLEAR / 2, 2 * P.WALL, back=1)


def tub():
    t = floor_plate() + box(-P.WALL_X, P.WALL_X, P.TUB_Y0, P.TUB_Y0 + P.WALL, P.BELLY, P.BACK_Z)
    t += both(ring_wall() - shaft_groove() + pod() + cradle() + saddle()) + esc_screen()
    t += fence(P.ESC_X, P.ESC_Y, P.ESC, "ne") + fence(P.SWITCH_X, P.SWITCH_Y, (P.SWITCH[1], P.SWITCH[0]), "ew") + fence(P.VALVE_X, P.VALVE_Y, P.VALVE, "n")
    t = soften(t, P.FIL)
    slot = P.SW_SLOT
    return t - both(tub_bores()) - bd.Pos(P.SWITCH_X, P.SWITCH_Y, P.FLOOR) * bd.Box(slot[0], slot[1], 2 * P.FLOOR)


# --------------------------------------------------------------------------------------------------------- deck
def battery_bay():
    """Rear wall, front wall with the wire gate, shelves and corner stops of the battery."""
    c1, y0, wall = P.CHEEK_X1, P.DECK_Y0, P.DECK_Y0 + P.BACK_T
    b = box(-c1, c1, y0, wall, P.BACK_Z + P.BACK_GAP, P.DECK_Z)
    b += box(-c1, c1, P.FRONT_WALL_Y0, P.FRONT_WALL_Y1, P.SLAB_Z0, P.DECK_Z)
    b -= box(-P.WIRE_GATE[0], P.WIRE_GATE[0], P.FRONT_WALL_Y0 - 1, P.FRONT_WALL_Y1 + 1, P.WIRE_GATE[1], BIG)
    x, _, t = P.LEDGE
    stop = P.BAT[0] / 2 + P.BAT_GAP
    shelf = box(x, P.CHEEK_X0 + 1, wall - 1, P.SHELF_Y1, P.BAT_Z - t, P.BAT_Z) + box(stop, P.CHEEK_X0 + 1, wall - 1, P.CORNER_Y1, P.BAT_Z - t, P.BAT_Z + P.BAT[2] / 2)
    return b + both(shelf)


def ram_hanger():
    """Shelf between the cheeks with two ears round the ram's clevis."""
    x = P.CHEEK_X0 + 1
    z0, z1 = P.SLAB_Z0, P.SLAB_Z0 + P.SLAB_T
    slab = box(-x, x, P.FRONT_WALL_Y0, P.SLAB_Y1, z0, z1)
    front = P.ram(P.EAR_FRONT, P.EAR_H)[0]
    slab += box(-P.EAR_NUT - P.TONGUE, P.EAR_HEAD + P.TONGUE, P.FRONT_WALL_Y0, front + P.TONGUE, z0, z1)
    ear = [(P.FRONT_WALL_Y1, z1), (front, z1), P.ram(P.EAR_FRONT, P.EAR_H), P.ram(P.EAR_FRONT, -P.EAR_H), P.ram(P.EAR_REAR, -P.EAR_H),
           P.ram(P.EAR_REAR, P.EAR_H)]
    return slab + prism(ear, -P.EAR_NUT, -P.EAR_X0) + prism(ear, P.EAR_X0, P.EAR_HEAD)


def gussets():
    """Two wedges on the rear wall that carry the flap."""
    top, low, foot = P.GUSSET_Z
    y = P.DECK_Y0 + 1
    x0, x1 = P.FLAP_SCREW_X - P.GUSSET_W / 2, P.FLAP_SCREW_X + P.GUSSET_W / 2
    return both(prism([(y, top), flap_pt(top, P.FLAP_T), flap_pt(low, P.FLAP_T), (y, foot)], x0, x1))


def motor_stop():
    """Finger from the foot that stands behind the motor can."""
    x1, top = P.STOP_X, P.FOOT_Z + P.FOOT_T
    return (box(x1 - P.STOP_T, P.CHEEK_X0 + 1, P.STOP_Y0, P.STOP_Y1, P.FOOT_Z, top)
            + box(x1 - P.STOP_T, x1, P.STOP_Y0, P.STOP_Y1, P.STOP_Z0, top))


def deck_bores():
    x1 = P.EAR_HEAD
    b = x_rod(-BIG, BIG, P.HINGE_Y, P.HINGE_Z, P.PIN_D / 2 - P.PIN_PRESS)
    b += x_rod(0, x1 + 1, P.PIN_Y, P.PIN_Z, P.M2_CLEAR / 2) + x_rod(-P.EAR_NUT - 1, 0, P.PIN_Y, P.PIN_Z, P.INSERT_BORE / 2)
    b += x_rod(P.CHEEK_X0 - 1, BIG, P.PIN_Y, P.PIN_Z, P.DRIVER_R)
    b += both(rod((P.POST_X, P.POST_Y, P.FOOT_Z - 1), (0, 0, 1), P.M2_CLEAR / 2, 2 * P.FOOT_T))
    b += both(rod((P.REAR_SCREW_X, P.TUB_Y0, P.REAR_SCREW_Z), (0, 1, 0), P.INSERT_BORE / 2, BIG / 20))
    for x, z in flap_screws():
        b += blind((x, *flap_pt(z, P.FLAP_T)), FLAP_IN)
    return b


def deck():
    d = both(prism(P.CHEEK, P.CHEEK_X0, P.CHEEK_X1)) + battery_bay() + ram_hanger() + gussets()
    y0 = P.TUB_Y0 + P.WALL + P.TAB_GAP
    tab = box(P.REAR_SCREW_X - P.TAB_W / 2, P.REAR_SCREW_X + P.TAB_W / 2, y0, y0 + P.TAB_T, P.TAB_Z0, P.BACK_Z + 2)
    foot = box(P.CHEEK_X0, P.FOOT_X1, 0, P.FOOT_Y1, P.FOOT_Z, P.FOOT_Z + P.FOOT_T)
    return soften(d + both(tab + foot + motor_stop() + box(P.CHEEK_X0 + 1, *P.HOOD)), P.FIL) - deck_bores()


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
    pad = sheet([(P.ARM_X0, P.PAD_U0), (P.ARM_X1, P.PAD_U0), (P.ARM_X1, P.PAD_U1), (P.ARM_X0, P.PAD_U1)], P.ARM_TOP, -P.PLATE_T + P.FUSE)
    p = soften(sheet(mirrored(P.PLATE), -P.PLATE_T, 0.0) + both(pad), P.FIL)
    for x, u in plate_screws():
        p -= rod((x, *P.slope(u)), DOWN, P.M2_CLEAR / 2, 2 * (P.PLATE_T + P.PAD_T), back=2)
    return p


def tip():
    """Titanium front plate; it laps under the black plate."""
    _, front, _, notch = P.PLATE
    pts = [(notch[0] - P.TIP_SIDE, notch[1] - P.TIP_LAP), (front[0], front[1] - P.TIP_LAP), (P.FRONT_W, P.TIP_U1)]
    t = sheet(mirrored(pts), -P.PLATE_T - P.TIP_T, -P.PLATE_T)
    for x, u in tip_screws():
        t -= rod((x, *P.slope(u)), DOWN, P.M2_CLEAR / 2, 2 * P.PLATE_T + P.TIP_T, back=2)
    return t


def skirt():
    """1 mm UHMW sheet, bent once, dragging on the floor in front."""
    v = -P.PLATE_T - P.TIP_T
    knee = P.slope_at_z(P.SKIRT_BEND_Z, v)
    line = bd.Polyline(*[(0, *p) for p in (P.slope(P.SKIRT_U0, v), knee, (P.SKIRT_Y1, P.SKIRT_LIFT + P.SKIRT_T))])
    line = bd.fillet(line.vertices().sort_by(bd.Axis.Y)[1:2], P.SKIRT_R)
    sides = [bd.make_face(bd.offset(line, P.SKIRT_T, side=s, closed=True).edges()) for s in (bd.Side.LEFT, bd.Side.RIGHT)]
    face = min(sides, key=lambda f: f.center().Z)
    s = bd.Pos(-P.FRONT_W, 0, 0) * bd.extrude(face, amount=2 * P.FRONT_W, dir=(1, 0, 0))
    for x, u in tip_screws():
        s -= rod((x, *P.slope(u)), DOWN, P.M2_CLEAR / 2, 2 * (P.PLATE_T + P.TIP_T), back=2)
    return s


def arm():
    """One hinge arm: a straight bar under the flipper sheets with the hinge eye at its rear end."""
    x0, x1, top, low = P.ARM_X0, P.ARM_X1, P.ARM_TOP, P.ARM_TOP - P.ARM_T
    y, z = P.HINGE_Y, P.HINGE_Z
    down = (y - P.EYE_R * P.S, z - P.EYE_R * P.C)
    up = P.slope((y - P.TOP_Y) * P.C - (z - P.TOP_Z) * P.S, top)
    bar = prism([P.slope(P.ARM_U0, top), P.slope(P.ARM_U1, top), P.slope(P.ARM_U1, low), P.slope(P.ARM_U0, low)], x0, x1)
    neck = prism([up, P.slope(P.ARM_U0 + 1, top), P.slope(P.ARM_U0 + 1, low), down], x0, x1)
    return bar + neck + (x_rod(x0, x1, y, z, P.EYE_R) - under(top))


def push_bar():
    """Cross bar between the arms, as deep as they are, that the ram's rod pushes on."""
    x, u0, u1 = P.ARM_X0 + 1, P.PUSH_U0, P.PUSH_U0 + P.PUSH_T
    return sheet([(-x, u0), (x, u0), (x, u1), (-x, u1)], P.ARM_TOP - P.ARM_T, P.ARM_TOP)


def arms():
    a = soften(both(arm()) + push_bar(), P.FIL) - x_rod(-BIG, BIG, P.HINGE_Y, P.HINGE_Z, P.PIN_D / 2 + P.RUN)
    for x, u in plate_screws() + tip_screws():
        a -= rod((x, *P.slope(u, P.ARM_TOP)), DOWN, P.INSERT_BORE / 2, 2 * P.ARM_T, back=1)
    return a


def hinge_pin():
    return x_rod(-P.CHEEK_X1, P.CHEEK_X1, P.HINGE_Y, P.HINGE_Z, P.PIN_D / 2)


# -------------------------------------------------------------------------------------------------------- drive
def gear(z, y, gap=False):
    g = spur(P.MODULE, z, P.GEAR_W, gap=gap) & bd.Cylinder(P.MODULE * (z / 2 + P.TOOTH_TOP), 2 * P.GEAR_W)
    return bd.Plane(origin=((P.GEAR_X0 + P.GEAR_X1) / 2, y, P.AXLE_Z), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * g


def dish(y, end):
    """Hub blank: gear, barrel dished on the outside like the real one, and a centre boss up to `end`."""
    z, x0, web = P.AXLE_Z, P.GEAR_X1 - P.FUSE, P.GEAR_X1 + P.HUB_WEB
    ring = x_rod(web, P.TYRE_X1 + 1, y, z, P.HUB_R - P.HUB_RIM) - x_rod(web, P.TYRE_X1 + 1, y, z, P.BOSS_R)
    inner = [e for e in ring.edges() if abs(e.center().X - web) < P.FUSE and e.geom_type == bd.GeomType.CIRCLE]
    h = gear(P.HUB_Z, y) + x_rod(x0, P.TYRE_X1, y, z, P.HUB_R) - bd.fillet(inner, P.FIL)
    return h + x_rod(x0, end, y, z, P.BOSS_R)


def hub_front():
    y, z = P.FRONT_Y, P.AXLE_Z
    r = 2 * P.SHAFT_R
    return dish(y, P.TYRE_X1) - (x_rod(0, BIG, y, z, P.SHAFT_R) - box(0, BIG, y - r, y + r, z + P.SHAFT_FLAT, z + r))


def hub_rear():
    return dish(P.REAR_Y, P.HUB_END) - x_rod(0, BIG, P.REAR_Y, P.AXLE_Z, P.AXLE_D / 2 + P.RUN)


def tyre(y):
    """Saw-tooth ribbed TPU tyre."""
    n, r, pts = P.RIBS, P.WHEEL_R, []
    for i in range(n):
        for a, q in ((i, r), (i + P.RIB_LEAN, r - P.RIB_H)):
            t = math.radians(360 * a / n)
            pts.append((y + q * math.cos(t), P.AXLE_Z + q * math.sin(t)))
    return prism(pts, P.TYRE_X0, P.TYRE_X1) - x_rod(0, BIG, y, P.AXLE_Z, P.HUB_R)


def idler():
    y, z = P.IDLER_Y, P.AXLE_Z
    boss = x_rod(P.GEAR_X0, P.HUB_END, y, z, P.BOSS_R)
    g = gear(P.IDLER_Z, y, gap=True) + boss
    foot = [e for e in g.edges() if e.geom_type == bd.GeomType.CIRCLE and abs(e.center().X - P.GEAR_X1) < P.FUSE and abs(e.radius - P.BOSS_R) < P.FUSE]
    return bd.fillet(foot, P.FIL) - x_rod(0, BIG, y, z, P.AXLE_D / 2 + P.RUN)


def axle(y):
    return x_rod(P.WALL_X, P.RAIL_X, y, P.AXLE_Z, P.AXLE_D / 2) - x_rod(0, BIG, y, P.AXLE_Z, P.AXLE_ID / 2)


def rail():
    r = prism(P.RAIL, P.RAIL_X, P.RAIL_X + P.RAIL_T)
    for y, z in rail_screws():
        r -= x_rod(P.RAIL_X - 1, P.RAIL_X + 2, y, z, P.M2_CLEAR / 2)
    return r


def rail_screws():
    return [(P.REAR_Y, P.AXLE_Z), (P.IDLER_Y, P.AXLE_Z)] + P.RAIL_POD_SCREWS


SIDED = {"rail": rail, "idler": idler, "axle_rear": lambda: axle(P.REAR_Y), "axle_idler": lambda: axle(P.IDLER_Y),
         "hub_front": hub_front, "hub_rear": hub_rear,
         "tyre_front": lambda: tyre(P.FRONT_Y), "tyre_rear": lambda: tyre(P.REAR_Y)}
SINGLE = {"tub": tub, "deck": deck, "flap": flap, "plate": plate, "tip": tip, "skirt": skirt, "arms": arms, "hinge_pin": hinge_pin}


def make(name):
    if name in SINGLE:
        return SINGLE[name]()
    base, side = name.rsplit("_", 1)
    part = SIDED[base]()
    return part if side == "r" else bd.mirror(part, bd.Plane.YZ)
