"""GNC manufactured parts, built in world coordinates in the pose of the photo (floor Z = 0)."""
import math

import build123d as bd

from robot.cad.rounding import at_mid, soften

from . import params as P

BIG = 200.0
MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


# ------------------------------------------------------------------------------------------------------- helpers
def prism(yz, x0, x1):
    """Solid between x0 and x1 with the given (y, z) outline."""
    face = bd.make_face(bd.Polyline(*[(0, y, z) for y, z in yz], close=True))
    return bd.Pos(x0, 0, 0) * bd.extrude(face, amount=x1 - x0, dir=(1, 0, 0))


def box(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), y1 - y0, z1 - z0)


def flip(part):
    return bd.mirror(part, bd.Plane.YZ)


def x_rod(x0, x1, yz, r):
    return bd.Plane(origin=(x0, *yz), z_dir=(1, 0, 0)) * bd.Cylinder(r, x1 - x0, align=MIN)


def bore(at, direction, r, length, back=P.OVER):
    """Round cutter from `back` before the point, `length` deep, with a rounded blind end."""
    c = bd.Cylinder(r, length + back, align=MIN)
    c = bd.fillet(c.edges().sort_by(bd.Axis.Z)[-1], P.FIL)
    return bd.Plane(origin=at, z_dir=direction) * bd.Pos(0, 0, -back) * c


def round_inside(sketch, r):
    """Fillet every concave corner of a sketch that takes the radius."""
    face = sketch
    for v in list(sketch.vertices()):
        try:
            out = bd.fillet([min(face.vertices(), key=lambda q: (bd.Vector(q) - bd.Vector(v)).length)], r)
        except Exception:  # OCC raises many kinds of errors for a corner that does not fit
            continue
        if out.area > face.area:
            face = out
    return face


def drill(at, direction, r):
    return bd.Plane(origin=at, z_dir=direction) * bd.Pos(0, 0, -P.OVER) * bd.Cylinder(r, P.TALL / 2, align=MIN)


DOWN, BACK = (0, 0, -1), (0, -1, 0)


# ------------------------------------------------------------------------------------------------------- the pods
def outline(inset=0.0):
    """Plan of the right pod between rear wall and nose, moved inwards by `inset`."""
    x0, x1, xw = P.POD_X0 + inset, P.POD_X1 - inset, P.POD_XW - inset
    y0, y1, a, b = P.REAR_Y + inset, P.NOSE_Y1 - inset, P.WIDE_Y0 + inset, P.WIDE_Y1 - inset
    return [(x0, y0), (x1, y0), (x1, a), (xw, a), (xw, b), (x1, b), (x1, y1), (x0, y1)]


def plan(points, z0, z1, fil=0.0):
    sk = bd.make_face(bd.Polyline(*points, close=True))
    notch = [v for v in sk.vertices() if abs(v.X) < P.POD_XW - 2 * P.WALL and P.WIDE_Y0 - P.WALL < v.Y < P.WIDE_Y1 + P.WALL]
    if fil:
        sk = bd.fillet(sk.vertices(), fil)
    else:                       # only the inside corners between the wide middle and the wheel bays
        sk = bd.fillet(notch, P.FIL)
    return bd.extrude(bd.Pos(0, 0, z0) * sk, amount=z1 - z0)


def under_lid():
    """Everything above the lid's underside."""
    y0 = P.SLOPE_Y0
    knee = y0 + (P.slope_z(y0, P.SLOPE_T) - P.RIM_Z) / math.tan(P.SLOPE)
    cut = prism([(-BIG, P.RIM_Z), (knee, P.RIM_Z), (BIG, P.slope_z(BIG, P.SLOPE_T)), (BIG, BIG), (-BIG, BIG)], -BIG, BIG)
    return cut - box(-BIG, BIG, -BIG, BIG, -BIG, P.NOSE_TOP)


def shell():
    """Right pod: floor, walls and the solid nose that carries the wedge screws."""
    pod = plan(outline(), P.BELLY_Z, P.TOP_Z)
    inner = outline(P.WALL)
    cavity = [(x, min(y, P.NOSE_Y0)) for x, y in inner]
    room = plan(cavity, P.FLOOR_Z, P.TALL, P.FIL)
    pod -= bd.fillet(room.faces().sort_by(bd.Axis.Z)[0].edges(), P.FLOOR_FIL)
    pod += box(P.POD_X1 - 1, P.HALF_W - P.FUSE, P.FLANGE_Y0, P.NOSE_Y1, P.BELLY_Z, P.TOP_Z)
    pod -= under_lid()
    step = box(0, BIG, P.WALL_END_Y, BIG, P.NOSE_TOP, BIG)
    return pod - bd.fillet(step.edges().filter_by(bd.Axis.X).group_by(bd.Axis.Y)[0].sort_by(bd.Axis.Z)[0], P.FIL)


def motor_envelope(front, gap=P.FIT):
    """Block that the motor needs, open to the top."""
    y = P.AXLE_FRONT if front else P.AXLE_REAR
    hy, hz = (P.FRONT_HALF_Y, P.FRONT_HALF_Z) if front else (P.REAR_HALF_Y, P.REAR_HALF_Z)
    return y, hy + gap, hz + gap


def cradles():
    """Two forks under each motor and a stop behind its can."""
    out = None
    for front in (True, False):
        y, hy, hz = motor_envelope(front)
        for x in P.CRADLE_X:
            lo, hi = y - hy - P.RIB, y + hy + P.RIB
            f = box(x - P.CRADLE_T / 2, x + P.CRADLE_T / 2, lo, hi, P.FLOOR_Z - P.FUSE, P.AXLE_Z + 1)
            f -= box(x - 2 * P.CRADLE_T, x + 2 * P.CRADLE_T, y - hy, y + hy, P.AXLE_Z - hz, BIG)
            out = f if out is None else out + f
        x0, x1 = P.IN_X0 - P.FUSE, P.STOP_X
        if front:                       # solder tabs lie flat at axle height: stop below them
            out += box(x0, x1, y - hy, y + hy, P.FLOOR_Z - P.FUSE, P.AXLE_Z - P.STOP_LOW)
        else:                           # tabs above and below the axle: a stop on either side, over the duct window
            for a, b in ((y - hy, y - hy + P.STOP_W), (y + hy - P.STOP_W, y + hy)):
                out += box(x0, x1, a, b, *(P.AXLE_Z + z for z in P.STOP_Z))
    return out


def shaft_slots():
    r = P.SLOT_W / 2
    out = None
    for y in (P.AXLE_REAR, P.AXLE_FRONT):
        s = x_rod(P.IN_X1 - 1, P.POD_X1 + 1, (y, P.AXLE_Z), r) + box(P.IN_X1 - 1, P.POD_X1 + 1, y - r, y + r, P.AXLE_Z, BIG)
        out = s if out is None else out + s
    y = P.AXLE_FRONT + r + P.WALL            # blunt the wall's tip between slot and slope
    return out + box(P.IN_X1 - 1, P.POD_X1 + 1, y - P.WALL - P.FUSE, y, P.slope_z(y, P.SLOPE_T), BIG)


def wall_boss(x, y):
    """Lid screw boss on the outer wall, tapering into it below."""
    r, wall = P.BOSS_D / 2, P.IN_X1 + P.FUSE
    prof = [(x - r, P.TALL), (x - r, P.CORBEL_Z + 2 * r), (wall, P.CORBEL_Z + 2 * r - (wall - x + r)), (wall, P.TALL)]
    face = bd.make_face(bd.Polyline(*[(px, y - r, z) for px, z in prof], close=True))
    return bd.extrude(face, amount=2 * r, dir=(0, 1, 0))


def battery_posts():
    """Four corner posts: ledge under the pack, upstand around it."""
    xi, yi, g = P.BAT_W / 2 + P.FIT, P.BAT_L / 2 + P.FIT, P.GUARD
    out = None
    for sy in (-1, 1):
        for sx in (-1, 1):
            xo = P.BAT_X + sx * (xi + g) if sx > 0 else P.IN_X0 - P.FUSE
            xa = P.BAT_X + sx * (xi - P.SHELF)
            ya, yo = P.BAT_Y + sy * (yi - P.SHELF), P.BAT_Y + sy * (yi + g)
            b = box(min(xa, xo), max(xa, xo), min(ya, yo), max(ya, yo), P.FLOOR_Z - P.FUSE, P.BAT_Z0 + P.GUARD_H)
            out = b if out is None else out + b
    return out - box(P.BAT_X - xi, P.BAT_X + xi, P.BAT_Y - yi, P.BAT_Y + yi, P.BAT_Z0, BIG)


def esc_fence():
    x, y, g = P.ESC_W / 2 + P.FIT, P.ESC_L / 2 + P.FIT, P.RIB
    f = box(P.ESC_X + x, P.ESC_X + x + g, P.ESC_Y - y / 2, P.ESC_Y + y / 2, P.FLOOR_Z - P.FUSE, P.FLOOR_Z + 2)
    return f


def servo_posts():
    """Two posts whose slots take the servo's ears, and a pad under the far end of its body (left pod)."""
    x0, x1 = P.POST_X[0], P.POST_X[1] - P.FUSE * -1
    z0, half = P.FLOOR_Z - P.FUSE, P.SERVO_L / 2 + P.FIT
    ear = P.EAR_L / 2 + P.FIT
    out = box(*P.SERVO_PAD_X, P.SERVO_Y - half + 3, P.SERVO_Y + half - 3, z0, P.PIVOT_Z - P.SERVO_W / 2 - P.FIT / 2)
    for s in (-1, 1):
        a, b = P.SERVO_Y + s * half, P.POST_END[s]
        post = box(x0, x1, min(a, b), max(a, b), z0, P.POST_TOP)
        e0, e1 = P.SERVO_Y + s * (half - 1), P.SERVO_Y + s * ear
        post -= box(P.SERVO_X + P.EAR_X0 - P.FIT, P.SERVO_X + P.EAR_X1 + P.FIT, min(e0, e1), max(e0, e1),
                    P.PIVOT_Z - P.SERVO_W / 2 - P.FIT / 2, BIG)
        out += post
    return out


def left_columns():
    """Lid screw columns beside the servo posts, tied to them."""
    r, z0 = P.BOSS_D / 2, P.FLOOR_Z - P.FUSE
    out = None
    for (x, y), s in zip(P.LID_SCREWS_L, (-1, 1)):
        back = P.SERVO_Y + P.SERVO_L / 2 + P.FIT if s > 0 else y - r      # flush with the post
        c = box(x - r, x + r, back, y + r, z0, BIG / 2)
        if s > 0:
            c += box(x, P.POST_X[0] + 1, back, P.POST_END[s], z0, P.POST_TOP)
        out = c if out is None else out + c
    return out


def bridge():
    """Floor, rear wall and wire duct between the pods."""
    x = P.POD_X0 + P.FUSE
    b = box(-x, x, P.REAR_Y, P.BRIDGE_Y1, P.BELLY_Z, P.FLOOR_Z)
    r = P.BRIDGE_FIL            # rounded corners where the floor's front edge meets the pods
    for s in (-1, 1):
        a, c = sorted((s * x, s * (P.POD_X0 - r)))
        b += box(a, c, P.BRIDGE_Y1 - r, P.BRIDGE_Y1 + r, P.BELLY_Z, P.FLOOR_Z) - \
            bd.Pos(s * (P.POD_X0 - r), P.BRIDGE_Y1 + r, 0) * bd.Cylinder(r, P.TALL)
    b += box(-x, x, P.REAR_Y, P.REAR_Y + P.WALL, P.BELLY_Z, P.REAR_WALL_Z)
    b += box(-x, x, P.REAR_Y, P.DUCT_Y1, P.DUCT_TOP - P.RIB, P.DUCT_TOP)
    return b + box(-x, x, P.DUCT_Y1 - P.RIB, P.DUCT_Y1, P.BELLY_Z, P.DUCT_TOP)


def lid_bores(side):
    return P.LID_SCREWS_R if side > 0 else P.LID_SCREWS_L


def wedge_screws(side):
    return [(side * x, P.WEDGE_SEAT_Y, P.WEDGE_SCREW_Z) for x in P.WEDGE_SCREW_X]


def near_flange(p):
    """The flange behind the nose block, on the pod's outer wall."""
    return abs(abs(p.X) - P.POD_X1) < 1 and abs(p.Y - P.FLANGE_Y0) < 1


def near_post(p):
    """Corners of the front servo post that carry load: at the lid column, and at the inner wall."""
    end = P.LID_SCREWS_L[1][1] + P.BOSS_D / 2
    if p.X < P.POST_X[1] and P.LID_SCREWS_L[1][1] - P.BOSS_D < p.Y < end + P.FIT and abs(p.Z - P.FLOOR_Z) < P.FIT:
        return True             # foot of the post and the column
    at_column = abs(p.X - P.POST_X[0]) < 2 and abs(p.Y - P.LID_SCREWS_L[1][1]) < P.BOSS_D
    return at_column or (abs(p.X - P.POST_X[1]) < 1 and abs(p.Z - P.POST_TOP) < 1)


def tub():
    right = shell() + cradles()
    left = flip(shell()) + servo_posts() + (left_columns() - under_lid())
    left = soften(left, P.FIL, at_mid(near_post)) + flip(cradles())
    for x, y in P.LID_SCREWS_R:
        right += wall_boss(x, y) - under_lid()
    right += battery_posts() + esc_fence()
    t = right + left + bridge()
    y0, y1, top = P.DUCT_WIN
    reach = P.IN_X0 + P.FLOOR_FIL + P.FIT       # past the rounded floor edge
    t -= box(-reach, reach, y0, y1, P.FLOOR_Z, top)
    s = P.SERVO_L / 2 + P.FIT
    t -= box(-P.IN_X0 - P.FUSE, 1 - P.POD_X0, P.SERVO_Y - s, P.SERVO_Y + s, P.PIVOT_Z - P.SERVO_W / 2 - P.FIT / 2, BIG)
    t = soften(t, P.FIL, at_mid(near_flange))
    t -= shaft_slots() + flip(shaft_slots())
    for side in (-1, 1):
        for x, y in lid_bores(side):
            t -= bore((x, y, P.RIM_Z), DOWN, P.BORE_D / 2, P.INSERT_L + P.SCREW_ROOM)
        for x, _, z in wedge_screws(side):
            t -= bore((x, P.NOSE_Y1, z), BACK, P.BORE_D / 2, P.INSERT_L + P.SCREW_ROOM)
    return bd.Part([max(t.solids(), key=lambda q: q.volume)])


# --------------------------------------------------------------------------------------------------------- lids
def switch_box(margin):
    """Through-cutter round the slide switch."""
    x, y = P.SW_L / 2 + margin, P.SW_W / 2 + margin
    return box(P.SW_X - x, P.SW_X + x, P.SW_Y - y, P.SW_Y + y, 0, BIG)


def under_slope():
    """Everything below the lid's sloped outside."""
    return prism([(0, 0), (P.SLOPE_Y1, 0), (P.SLOPE_Y1, P.FOOT_Z), (P.SLOPE_Y0, P.TOP_Z), (0, P.TOP_Z)], 0, BIG)


def lid(side):
    """Top plate and sloped front in one print, ribs underneath hold motors, battery and servo down."""
    pod = plan(outline(), P.FOOT_Z - 1, P.TOP_Z)
    pod -= prism([(P.SLOPE_Y0, P.TOP_Z), (BIG, P.slope_z(BIG)), (BIG, BIG), (P.SLOPE_Y0, BIG)], -BIG, BIG)
    skin = pod & under_lid()
    skin -= box(0, BIG, P.FOOT_END_Y, BIG, -BIG, BIG) + box(0, BIG, -BIG, BIG, -BIG, P.NOSE_TOP + P.SEAT_GAP)
    cheek = box(0, BIG, P.WALL_END_Y + P.FIL, P.FOOT_END_Y, P.NOSE_TOP + P.SEAT_GAP, P.TOP_Z)
    for x0, x1 in ((P.POD_X0, P.IN_X0), (P.IN_X1, P.POD_X1)):
        skin += cheek & box(x0, x1, 0, BIG, 0, BIG) & under_slope()
    ribs, cap = None, under_lid()
    for front in (True, False):
        y, hy, hz = motor_envelope(front, P.SLACK)
        for x in P.CRADLE_X:
            r = box(x - P.RIB / 2, x + P.RIB / 2, y - hy + P.RIB_IN, y + hy - P.RIB_IN, P.AXLE_Z + hz, P.TOP_Z) - cap
            ribs = r if ribs is None else ribs + r
    if side > 0:
        top = P.BAT_Z0 + P.BAT_H + P.SLACK
        for x in (P.BAT_X - P.BAT_RIB_X, P.BAT_X + P.BAT_RIB_X):
            ribs += box(x - P.RIB / 2, x + P.RIB / 2, P.BAT_Y - P.BAT_RIB_Y, P.BAT_Y + P.BAT_RIB_Y, top, P.RIM_Z)
        hole, frame = (switch_box(m) for m in (P.SHAFT_FIT, P.RIB + P.SHAFT_FIT))
        part = skin + ribs + (frame & box(0, BIG, -BIG, BIG, P.RIM_Z - P.SW_FRAME_H, P.RIM_Z)) - hole
    else:
        top, half = P.PIVOT_Z + P.SERVO_W / 2 + P.SLACK, P.SERVO_L / 2
        for x in (-P.SERVO_PAD_X[0] - P.RIB, -P.SERVO_X + 1):
            ribs += box(x - P.RIB / 2, x + P.RIB / 2, P.SERVO_Y - half + P.SERVO_RIB_IN, P.SERVO_Y + half - P.SERVO_RIB_IN, top, P.RIM_Z)
        ribs += box(P.POD_X0, P.IN_X0 - P.FIT, P.SERVO_Y - half + P.SERVO_SKIRT, P.SERVO_Y + half - P.SERVO_SKIRT, top, P.RIM_Z)
        part = soften(skin + ribs, P.FIL, at_mid(lambda p: p.X < P.IN_X0 + P.FUSE))
    if side < 0:
        part = flip(part)
    for x, y in lid_bores(side):
        part -= drill((x, y, P.TOP_Z), DOWN, P.CLEAR_D / 2)
    return bd.Part([max(part.solids(), key=lambda q: q.volume)])


# ------------------------------------------------------------------------------------------------- wedge and fork
def fork_profile():
    c, r = (P.FORK_PIN_Y, P.FORK_PIN_Z), P.FORK_KNUCKLE_R
    low, up = P.FORK_UNDER, P.FORK_UNDER + P.FORK_BAR_H
    knuckle = bd.Pos(*c) * bd.Circle(r)
    heel = c[0] + r + 2
    blade = [(c[0], c[1] - r), (heel, low), (P.FORK_TIP_Y, low), (P.FORK_TIP_Y, low + P.FORK_TIP_T), (P.FORK_PEAK_Y, P.FORK_PEAK_Z),
             (P.FORK_STEP_Y, up), (heel + 2, up), (c[0], c[1] + r)]
    sk = knuckle + bd.make_face(bd.Polyline(*blade, close=True))
    return round_inside(sk, P.FIL)


def fork(side):
    sk = fork_profile() - bd.Pos(P.FORK_PIN_Y, P.FORK_PIN_Z) * bd.Circle(P.PIN_D / 2 + 0.1)
    x = side * P.FORK_X - P.FORK_T / 2
    return bd.extrude(bd.Plane(origin=(x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * sk, amount=P.FORK_T)


def fork_pin(side):
    x0, x1 = sorted(side * x for x in P.PIN_X)
    return x_rod(x0, x1, (P.FORK_PIN_Y, P.FORK_PIN_Z), P.PIN_D / 2)


def wedge(side):
    """Milled wedge block, two screws from the front, slot and pin bore for its fork."""
    prof = [(P.WEDGE_Y0, P.WEDGE_TOP_Z), (P.WEDGE_TOP_Y, P.WEDGE_TOP_Z), (P.WEDGE_TIP_Y, P.WEDGE_LOW + P.WEDGE_EDGE),
            (P.WEDGE_TIP_Y, P.WEDGE_LOW), *P.WEDGE_HEEL]
    w = prism(prof, P.POD_X0, P.HALF_W)
    c, r = (P.FORK_PIN_Y, P.FORK_PIN_Z), P.FORK_KNUCKLE_R + P.FORK_GAP
    hx = P.FORK_T / 2 + P.FORK_GAP
    x0, x1 = P.FORK_X - hx, P.FORK_X + hx
    rise = math.tan(math.radians(P.FORK_LIFT_DEG))
    roof = c[1] + r + (P.WEDGE_BLUNT_Y + P.POCKET_FIL - c[0]) * rise       # clears the lifted fork up to the open mouth
    w -= box(x0, x1, c[0] - r, BIG, 0, roof) + box(x0, x1, 0, BIG, 0, P.WEDGE_HEEL[-1][1])
    mouth = box(x0, x1, P.WEDGE_BLUNT_Y, BIG, 0, BIG)
    w -= bd.fillet(mouth.edges().filter_by(bd.Axis.Z).group_by(bd.Axis.Y)[0], P.POCKET_FIL)       # end mill radius
    w -= x_rod(P.PIN_X[0], P.HALF_W + 1, c, (P.PIN_D - P.PIN_PRESS) / 2)
    a, h, up = P.WEDGE_POCKET
    for x, _, z in wedge_screws(1):
        pocket = box(x - a / 2, x + a / 2, P.WEDGE_SEAT_Y, BIG, z - h / 2, z + h / 2 + up)
        pocket = bd.fillet(pocket.edges().filter_by(bd.Axis.Y), P.POCKET_FIL)
        w -= bd.fillet(pocket.faces().sort_by(bd.Axis.Y)[0].edges(), P.FIL)
        w -= drill((x, P.WEDGE_SEAT_Y + 1, z), BACK, P.CLEAR_D / 2)
    return w if side > 0 else flip(w)


# ---------------------------------------------------------------------------------------------------------- arm
# param: organic side view of the rake traced from the photo through the solved camera
def rake_section():
    """Side view (y, z): scoop lip, back, hook."""
    tip, lip = (45.6, 91.6), (-27.8, 43.6)
    back = bd.Spline(lip, (-13.4, 50.3), (-5.0, 60.8), (-3.7, 68.5), (-3.9, 76.7), (-2.5, 84.4), (2.2, 92.2), (8.8, 98.0),
                     (17.1, 101.9), (25.8, 103.6), (33.9, 102.8), (40.6, 100.2), (46.4, 96.0))
    front = bd.Spline(tip, (39.2, 95.6), (32.5, 98.3), (25.4, 99.0), (18.7, 97.3), (11.7, 93.0), (6.3, 87.2), (3.0, 80.8),
                      (2.0, 75.2), (2.9, 68.6), (5.9, 62.2))
    under = bd.Spline((-4.0, 49.2), (-8.5, 46.0), (-14.5, 43.7), (-21.4, 42.6), (-27.6, 42.8))
    edges = [back, bd.Line((46.4, 96.0), tip), front, bd.Line((5.9, 62.2), (-4.0, 49.2)), under, bd.Line((-27.6, 42.8), lip)]
    return bd.make_face(edges)


def yz_extrude(sketch, x0, x1):
    return bd.extrude(bd.Plane(origin=(x0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * sketch, amount=x1 - x0)


def stem_point(along, square):
    """(y, z) from the servo axis: `along` up the stem, `square` towards the front."""
    c, s = math.cos(P.STEM_A), math.sin(P.STEM_A)
    return (P.PIVOT_Y - along * c + square * s, P.PIVOT_Z + along * s + square * c)


def stem_front():
    """Distance of the stem's front face from the servo axis."""
    return (P.STEM_C - P.STEM_K * P.PIVOT_Y - P.PIVOT_Z) / math.hypot(1, P.STEM_K)


def arm():
    half = P.HEAD_W / 2
    a = yz_extrude(rake_section(), -half, half)
    f, t = stem_front(), P.STEM_T
    up = (P.SLOT_Z - 1.5 - P.PIVOT_Z) / math.sin(P.STEM_A)
    low = P.STEM_FOOT_R
    stem = prism([stem_point(0, f), stem_point(up, f), stem_point(up, f - t), stem_point(0, f - t)], -P.STEM_W / 2, P.STEM_W / 2)
    stem += x_rod(-P.STEM_W / 2, P.STEM_W / 2, stem_point(0, f - low), low)
    a += stem - box(-BIG, BIG, -BIG, BIG, P.SLOT_Z - 1.5, BIG)
    a = soften(a, P.STEM_FIL, at_mid(lambda p: abs(p.X) > P.STEM_W / 2 - 1 and abs(p.X) < P.STEM_W / 2 + 1))
    pitch = (P.HEAD_W - P.TINE_W) / (P.TINES - 1)
    gap = pitch - P.TINE_W
    sin_f, cos_f = math.cos(P.RAKE_FACE_A), math.sin(P.RAKE_FACE_A)
    for i in range(P.TINES - 1):
        x = -half + P.TINE_W + gap / 2 + i * pitch
        end = bd.Pos(0, 0, P.SLOT_Z + gap / 2)
        slot = box(x - gap / 2, x + gap / 2, -BIG, BIG, P.SLOT_Z + gap / 2, BIG)
        slot += end * bd.Pos(x, 0, 0) * bd.Rot(90, 0, 0) * bd.Cylinder(gap / 2, BIG)
        (cy, cz), n = P.LIP_CUT, (cos_f * P.LIP_CUT_L, sin_f * P.LIP_CUT_L)
        slot += prism([(cy + n[0], cz - n[1]), (cy - n[0], cz + n[1]), (-BIG, cz + n[1]), (-BIG, 0), (cy + n[0], 0)], x - gap / 2, x + gap / 2)
        a -= slot
    for d in P.HORN_SCREWS:
        a -= bore((P.HORN_X, *stem_point(d, f - t / 2)), (1, 0, 0), P.BORE_D / 2, P.INSERT_L + P.SCREW_ROOM)
    return bd.Part([max(a.solids(), key=lambda q: q.volume)])


def horn():
    """White servo horn: hub on the output, lever screwed to the stem's left face."""
    x1, x0, mid = P.HORN_X, P.HORN_X - P.HORN_T, stem_front() - P.STEM_T / 2
    end = stem_point(P.HORN_L, mid)
    a, b = (P.PIVOT_Y, P.PIVOT_Z), end
    d = bd.Vector(b[0] - a[0], b[1] - a[1])
    n = bd.Vector(-d.Y, d.X).normalized()
    r0, r1 = P.HORN_R0, P.HORN_R1
    lever = bd.Pos(*a) * bd.Circle(r0) + bd.Pos(*b) * bd.Circle(r1)
    lever += bd.make_face(bd.Polyline(*[(a[0] + n.X * r0, a[1] + n.Y * r0), (b[0] + n.X * r1, b[1] + n.Y * r1),
                                        (b[0] - n.X * r1, b[1] - n.Y * r1), (a[0] - n.X * r0, a[1] - n.Y * r0)], close=True))
    h = yz_extrude(lever, x0, x1) + x_rod(P.SERVO_FACE_X + 0.1, x0 + P.FUSE, a, r0 - 0.4)
    for s in P.HORN_SCREWS:
        h -= drill((x0, *stem_point(s, mid)), (1, 0, 0), P.CLEAR_D / 2)
    return h


# ------------------------------------------------------------------------------------------------------- wheels
def wheel(side, y, flat_y):
    """One-piece TPU wheel: ribbed rim, outer disc with four leaf windows, D-bore hub."""
    r, d = P.WHEEL_D / 2, P.SHAFT_D
    rim = bd.Circle(r) - bd.PolarLocations(r, P.RIBS) * bd.Rectangle(2 * P.RIB_D, P.RIB_GAP) - bd.Circle(r - P.RIM_T)
    lens = bd.Pos(P.LEAF_R - 1.7, 0) * bd.Circle(P.LEAF_R) & bd.Pos(1.7 - P.LEAF_R, 0) * bd.Circle(P.LEAF_R)
    disc = bd.Circle(r - P.RIM_T + P.FUSE) - bd.PolarLocations(P.LEAF_PCR, P.LEAVES) * lens
    shaft = bd.Circle(d / 2 - P.BORE_PRESS) & bd.Pos(0, -P.SHAFT_FLAT - P.BORE_PRESS) * bd.Rectangle(2 * d, d)
    shaft = bd.Rot(0, 0, 90 if flat_y else 0) * shaft       # the rear motors stand on edge
    w = bd.extrude(rim, amount=P.WHEEL_W) + bd.extrude(bd.Circle(P.HUB_R), amount=P.WHEEL_W)
    w += bd.Pos(0, 0, P.WHEEL_W - P.DISC_T) * bd.extrude(disc, amount=P.DISC_T)
    w -= bd.extrude(shaft, amount=P.WHEEL_W - P.HUB_CAP)
    w = bd.Plane(origin=(P.WHEEL_X - P.WHEEL_W / 2, y, P.AXLE_Z), x_dir=(0, 1, 0), z_dir=(1, 0, 0)) * w
    return w if side > 0 else flip(w)


# ------------------------------------------------------------------------------------------------- eye stickers
def sticker_plane(side, out):
    """Sketch plane on a slope: local x = robot right from the eye's centre line, local y = down the slope."""
    return bd.Plane(origin=(side * P.EYE_X, *P.on_slope(0, out)), x_dir=(1, 0, 0),
                    z_dir=(0, math.sin(P.SLOPE), math.cos(P.SLOPE)))


def _polar(r, deg):
    a = math.radians(deg)
    return P.EYE_BALL[0] + r * math.sin(a), P.EYE_BALL[1] - r * math.cos(a)


def lash_angles():
    return [P.LASH_MID + (i - (P.LASHES - 1) / 2) * -P.LASH_STEP for i in range(P.LASHES)]


def eye(side):
    fan = [_polar(P.LID_FAN_R, a) for a in range(-66, 51, 9)]
    ball = bd.Pos(*P.EYE_BALL) * bd.Circle(P.EYE_BALL_R)
    white = ball + bd.make_face(bd.Polyline(P.EYE_BALL, *fan, close=True))
    return bd.extrude(sticker_plane(side, 0.0) * round_inside(white, P.EYE_FIL), amount=P.EYE_T)


def ink(side):
    """Black print: ring, pupil and lashes."""
    b = bd.Pos(*P.EYE_BALL)
    sk = b * bd.Circle(P.EYE_RING_R) - b * bd.Circle(P.EYE_IRIS_R) + (bd.Pos(*P.PUPIL) * bd.Circle(P.PUPIL_R) & b * bd.Circle(P.EYE_RING_R))
    sk = round_inside(sk, P.INK_FIL)
    for a in lash_angles():
        p, q = _polar(P.LASH_R[0], a), _polar(P.LASH_R[1], a)
        t = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        sk += bd.Pos((p[0] + q[0]) / 2, (p[1] + q[1]) / 2) * bd.Rot(0, 0, t) * bd.Rectangle(P.LASH_R[1] - P.LASH_R[0], P.LASH_W)
    return bd.extrude(sticker_plane(side, P.EYE_T) * sk, amount=P.INK_T)


# Parts drawn in a tilted frame are handed to the spec in that frame (so they cut flat).
TILT = {n: -P.SLOPE_DEG for n in ("eye_r", "eye_l", "ink_r", "ink_l")}


def local(name):
    """The part in its own sheet frame; the spec turns it back by TILT about X."""
    return bd.Rot(-TILT.get(name, 0.0), 0, 0) * PARTS[name]()


PARTS = {"tub": tub, "arm": arm, "horn": horn}
for _s, _t in ((1, "r"), (-1, "l")):
    PARTS |= {f"lid_{_t}": lambda s=_s: lid(s), f"wedgelet_{_t}": lambda s=_s: wedge(s), f"fork_{_t}": lambda s=_s: fork(s),
              f"pin_{_t}": lambda s=_s: fork_pin(s), f"eye_{_t}": lambda s=_s: eye(s), f"ink_{_t}": lambda s=_s: ink(s),
              f"wheel_f{_t}": lambda s=_s: wheel(s, P.AXLE_FRONT, False), f"wheel_r{_t}": lambda s=_s: wheel(s, P.AXLE_REAR, True)}
