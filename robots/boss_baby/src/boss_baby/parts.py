"""Boss Baby parts, one function per made part. World coordinates at rest, except wheels (axle frame) and everything that
turns with the disc (disc frame: z = spin axis = world +X, x = world -Z)."""
import math

import build123d as bd

from . import params as P


# ------------------------------------------------------------------------------------------------ helpers
def span(x0, x1, y0, y1, z0, z1):
    """Box from its limits."""
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def rod_x(r, x0, x1, y=0.0, z=0.0):
    return bd.Pos((x0 + x1) / 2, y, z) * bd.Rot(0, 90, 0) * bd.Cylinder(r, abs(x1 - x0))


def rod_y(r, y0, y1, x, z):
    return bd.Pos(x, (y0 + y1) / 2, z) * bd.Rot(90, 0, 0) * bd.Cylinder(r, abs(y1 - y0))


def rod_z(r, z0, z1, x=0.0, y=0.0):
    return bd.Pos(x, y, (z0 + z1) / 2) * bd.Cylinder(r, abs(z1 - z0))


def rod(r, a, b):
    """Round bar between two points."""
    a, b = bd.Vector(*a), bd.Vector(*b)
    return bd.extrude(bd.Plane(a, z_dir=b - a) * bd.Circle(r), (b - a).length)


def extrude_yz(points, x0, x1):
    return bd.Pos(x0, 0, 0) * bd.extrude(bd.Plane.YZ * bd.make_face(bd.Polyline(*points, close=True)), x1 - x0)


def extrude_xy(points, z0, z1):
    return bd.Pos(0, 0, z0) * bd.extrude(bd.make_face(bd.Polyline(*points, close=True)), z1 - z0)


def flip(part):
    return bd.mirror(part, bd.Plane.YZ)


def one(shape):
    s = shape.clean().solids()
    assert len(s) == 1, f"expected one solid, got {[round(v.volume, 2) for v in s]}"
    return s[0]


def pod_block(inset, z0, z1, big):
    """Right pod outline, `inset` inside the outer skin; `big` rounds the rear outer corner more."""
    x0, x1, y = P.POD_X0 + inset, P.POD_X1 - inset, P.POD_Y - inset
    block = span(x0, x1, -y, y, z0, z1)
    rear = [e for e in block.edges().filter_by(bd.Axis.Z) if e.center().X > P.WHEEL_X and e.center().Y < 0]
    front = [e for e in block.edges().filter_by(bd.Axis.Z) if e.center().X > P.WHEEL_X and e.center().Y > 0]
    block = bd.fillet(front, max(P.CORNER_R - inset, 0.5))
    rear = [e for e in block.edges().filter_by(bd.Axis.Z) if e.center().X > P.WHEEL_X and e.center().Y < 0 and e.center().X > P.POD_X1 - 6]
    rear = sorted(rear, key=lambda e: e.center().Y)[:1]
    return bd.fillet(rear, max((P.CORNER_R_BIG if big else P.CORNER_R) - inset, 0.5))


# ------------------------------------------------------------------------------------------------ pods
def wheel_slot():
    return span(P.WHEEL_X - P.SLOT_W / 2, P.WHEEL_X + P.SLOT_W / 2, P.WHEEL_Y - P.SLOT_L / 2, P.WHEEL_Y + P.SLOT_L / 2,
                P.BELLY_Z - 1, P.TOP_Z + 1)


def motor_cradle():
    """Walled pocket round the gearmotor, open at the top, notch for the terminals."""
    hx, hy = P.MOTOR_LEN / 2 + P.FIT, P.MOTOR_W / 2 + P.FIT
    t, top = P.WALL, P.LID_Z0 - 1.0
    x0, x1 = P.MOTOR_X - hx, P.MOTOR_X + hx
    cradle = span(x0 - t, x1 + t, P.WHEEL_Y - hy - t, P.WHEEL_Y + hy + t, P.FLOOR_Z, top)
    cradle -= span(x0, x1, P.WHEEL_Y - hy, P.WHEEL_Y + hy, -P.MOTOR_H / 2 - P.FIT, top + 1)
    cradle -= span(x0 - t - 1, x0 + 1, P.WHEEL_Y - 3.5, P.WHEEL_Y + 3.5, -3.0, top + 1)
    cradle -= span(x1 - 1, x1 + t + 1, P.WHEEL_Y - 2.2, P.WHEEL_Y + 2.2, -2.2, top + 1)   # shaft drops in from above
    return cradle


def screw_column(x, y):
    """Screw boss grown out of the nearest wall, its underside a 45 degree ramp so it prints without support."""
    r, z0, z1 = P.BOSS_R, P.LID_Z0 - P.BOSS_L, P.LID_Z0
    side = P.POD_X1 - x < P.POD_Y - abs(y)                     # the outer wall is the nearest one
    reach = (P.POD_X1 - x if side else P.POD_Y - abs(y))
    ramp = extrude_yz([(-r, z1), (reach, z1), (reach, z0 - reach - r), (-r, z0)], -r, r)
    return bd.Pos(x, y, 0) * bd.Rot(0, 0, -90 if side else (180 if y < 0 else 0)) * ramp


def pod(big):
    """Right pod tub: skin, floor, motor cradle, screw bosses, drilled for lid and bracket screws."""
    body = pod_block(0, P.BELLY_Z, P.LID_Z0, big) - pod_block(P.WALL, P.FLOOR_Z, P.LID_Z0 + 1, big)
    body += span(P.POD_X0, P.POD_X0 + P.WALL, -P.POD_Y, P.POD_Y, P.LID_Z0 - 1, P.TOP_Z)
    body += motor_cradle()
    inside = pod_block(P.WALL / 2, P.FLOOR_Z, P.LID_Z0, big)
    for x, y in P.LID_SCREWS:
        body += screw_column(x, y) & inside
    for x in P.BR_SCREW_X:
        body += rod_y(3.0, P.POD_Y - 6.6, P.POD_Y - 0.5, x, P.BR_SCREW_Z)
    for x, y in P.LID_SCREWS:
        body -= rod_z(P.M2_TAP / 2, P.LID_Z0 - P.BOSS_L + 0.8, P.LID_Z0 + 1, x, y)
    for x in P.BR_SCREW_X:
        body -= rod_y(P.M2_TAP / 2, P.POD_Y - 6.0, P.POD_Y + 1, x, P.BR_SCREW_Z)
    return body - wheel_slot()


def chassis():
    right, left = pod(False), pod(True)
    # stator plate: bolted to the inner wall, phase leads and the lowest stator screw head pass through it
    wall = (P.POD_X0 - 1, P.POD_X0 + P.WALL + 1)
    for y in P.PLATE_BOLT_Y:
        right -= rod_x(P.M2_CLEAR / 2, *wall, y, P.PLATE_BOLT_Z)
    right -= rod_x(P.PHASE_R, *wall, P.PHASE_Y, P.PHASE_Z)
    y, z = P.on_axis(P.BOLT_R, P.STATOR_ANG[2])
    right -= rod_x(P.M25_HEAD_R + 0.6, *wall, y, z)
    # ledge under the cut-back front corner of the right lid (photo)
    right += lid_corner(1.4, P.LID_Z0 - 1.4, P.LID_Z0) & pod_block(P.WALL / 2, P.FLOOR_Z, P.TOP_Z, False)
    # left upright stands in a gap of the inner wall, bolted from below
    half = P.PLATE_HALF + 0.1
    left -= span(P.POD_X0 - 1, P.POD_X0 + P.WALL + 0.01, P.AXIS_Y - half, P.AXIS_Y + half, P.FLOOR_Z, P.TOP_Z + 1)
    for y in P.FOOT_BOLT_Y:
        left -= rod_z(P.M2_CLEAR / 2, P.BELLY_Z - 1, P.FLOOR_Z + 1, P.POD_X0 + P.UPRIGHT_T / 2, y)
    left = flip(left)
    # battery ribs: behind it and at its outer end
    bx0, by0, by1 = P.BAT_X - P.BAT[0] / 2, P.BAT_Y - P.BAT[1] / 2, P.BAT_Y + P.BAT[1] / 2
    ribs = [span(bx0 - P.FIT - 1.2, bx0 - P.FIT, by0 + 6, by1 - 6, P.FLOOR_Z, 2.0) if bx0 - P.FIT - 1.2 > -P.POD_X1 + P.WALL else None,
            span(bx0 + 8, bx0 + 28, by0 - P.FIT - 1.2, by0 - P.FIT, P.FLOOR_Z, 2.0),
            span(bx0 + 18, bx0 + 34, by1 + P.FIT, by1 + P.FIT + 1.2, P.FLOOR_Z, 2.0)]
    for r in filter(None, ribs):
        left += r
    beam = span(-P.POD_X0 - 0.5, P.POD_X0 + 0.5, -P.POD_Y, P.BEAM_Y, P.BELLY_Z, P.TOP_Z)
    duct = span(-P.POD_X0 - 3, P.POD_X0 + 3, -P.POD_Y + P.WALL, P.BEAM_Y - P.WALL, P.FLOOR_Z, P.LID_Z0 - 1.5)
    # the duct stops short of the lid screw columns beside it
    body = right + left + (beam - span(-P.POD_X0 - 3, P.POD_X0 + 3, -P.POD_Y + P.WALL, P.BEAM_Y - P.WALL, P.FLOOR_Z, P.TOP_Z - P.WALL))
    body -= duct & span(-P.POD_X0 - P.WALL - 0.01, P.POD_X0 + P.WALL + 0.01, -P.POD_Y, P.POD_Y, P.BELLY_Z, P.LID_Z0)
    body -= span(P.SW_X - 6.15, P.SW_X + 6.15, -P.POD_Y - 1, P.SW_Y + 2.15, P.SW_Z - 2.25, P.SW_Z + 2.25)
    return one(body)


def lid_corner(grow, z0, z1):
    """Front inner corner the right lid leaves open (photo: the edge runs back from the front to the motor)."""
    x, y, g = P.POD_X0, P.POD_Y, grow
    return extrude_xy([(x, y), (x + 11 + g, y), (x + 5 + g, y - 4 - g), (x + 3.4 + g, 13 - g), (x, 13 - g)], z0, z1)


def lid(big):
    """Right top plate: wheel slot, screw counterbores, two rails that hold the gearmotor down."""
    plate = pod_block(0, P.LID_Z0, P.TOP_Z, big) & span(P.POD_X0 + P.WALL + 0.1, P.POD_X1, -P.POD_Y, P.POD_Y, P.LID_Z0, P.TOP_Z)
    for y in (P.WHEEL_Y - 3.6, P.WHEEL_Y + 3.6):
        plate += span(P.MOTOR_X - 9, P.MOTOR_X + 9, y - 0.8, y + 0.8, P.MOTOR_H / 2 + P.FIT, P.LID_Z0 + 0.5)
    for x, y in P.LID_SCREWS:
        plate -= rod_z(P.M2_CLEAR / 2, P.LID_Z0 - 1, P.TOP_Z + 1, x, y)
        plate -= rod_z(P.LID_HEAD_R, P.TOP_Z - P.LID_HEAD_D, P.TOP_Z + 1, x, y)
    return plate - wheel_slot()


def lid_r():
    y, _ = P.on_axis(P.BOLT_R, P.STATOR_ANG[2])
    plate = lid(False) - lid_corner(0, P.LID_Z0 - 1, P.TOP_Z + 1)
    plate -= span(P.POD_X0, P.POD_X0 + 5.6, y - 9.0, y + 3.6, P.LID_Z0 - 1, P.TOP_Z + 1)      # notch at the stator (photo)
    return one(plate - rod_z(P.LEAD_R + 0.2, P.LID_Z0 - 1, P.TOP_Z + 1, P.LEAD_X, P.LEAD_Y))


def lid_l():
    half = P.PLATE_HALF + 0.3
    plate = lid(True) - span(P.POD_X0, P.POD_X0 + P.UPRIGHT_T + 0.3, P.AXIS_Y - half, P.AXIS_Y + half, P.LID_Z0 - 1, P.TOP_Z + 1)
    plate = flip(plate)
    y0, y1 = P.BAT_Y - 5, P.BAT_Y + 5
    for x in (P.BAT_X - 14, P.BAT_X + 14):                                                    # rails over the battery
        plate += span(x - 0.8, x + 0.8, y0, y1, P.BAT_Z + P.BAT[2] / 2 + P.FIT, P.LID_Z0 + 0.5)
    return one(plate)


# ------------------------------------------------------------------------------------------------ weapon supports
def upright_outline(z0, top_r):
    """(y, z) face: straight foot, round top about the weapon axis, ear round the lock pin."""
    foot = bd.Pos(P.AXIS_Y, (z0 + P.AXIS_Z) / 2) * bd.Rectangle(2 * P.PLATE_HALF, P.AXIS_Z - z0)
    ring = bd.Pos(P.AXIS_Y, P.AXIS_Z) * bd.Circle(top_r)
    ear = bd.make_hull((bd.Pos(P.PIN_Y, P.PIN_Z) * bd.Circle(P.PIN_R + 1.8)).edges() + (bd.Pos(P.AXIS_Y, P.AXIS_Z) * bd.Circle(6)).edges())
    return bd.Plane.YZ * (foot + ring + ear)


def upright_r():
    x0, x1 = P.PLATE_X, P.POD_X0
    plate = bd.Pos(x0, 0, 0) * bd.extrude(upright_outline(P.BELLY_Z, P.CUP_R), x1 - x0)
    cut = (x0 - 1, x1 + 1)
    plate -= rod_x(2.8, *cut, P.AXIS_Y, P.AXIS_Z) + rod_x(P.PIN_R + 0.1, *cut, P.PIN_Y, P.PIN_Z)
    plate -= rod_x(P.PHASE_R, *cut, P.PHASE_Y, P.PHASE_Z)
    for a in P.STATOR_ANG:
        plate -= rod_x(P.M25_CLEAR / 2, *cut, *P.on_axis(P.BOLT_R, a))
    for y in P.PLATE_BOLT_Y:
        plate -= rod_x(1.6, x1 - 3.1, x1 + 1, y, P.PLATE_BOLT_Z) + rod_x(1.1, x0 - 1, x1, y, P.PLATE_BOLT_Z)
    return one(plate)


def upright_l():
    x0, x1 = -P.POD_X0 - P.UPRIGHT_T, -P.POD_X0
    plate = bd.Pos(x0, 0, 0) * bd.extrude(upright_outline(P.FLOOR_Z, P.PLATE_HALF), x1 - x0)
    cut = (x0 - 1, x1 + 1)
    plate -= rod_x(P.BEAR_R, x1 - P.BEAR_T, x1 + 1, P.AXIS_Y, P.AXIS_Z) + rod_x(P.MSHAFT_R + 1.1, *cut, P.AXIS_Y, P.AXIS_Z)
    plate -= rod_x(P.PIN_R + 0.1, *cut, P.PIN_Y, P.PIN_Z)
    for y in P.FOOT_BOLT_Y:
        plate -= rod_z(P.M2_TAP / 2, P.FLOOR_Z - 1, P.FLOOR_Z + 7.4, (x0 + x1) / 2, y)
    # hidden below the lid: only the two feet and a web between them carry load
    z0, z1 = P.FLOOR_Z + 2.0, P.LID_Z0 - 1.0
    window = span(*cut, P.AXIS_Y - 5.0, P.AXIS_Y + 5.0, z0, z1)
    plate -= bd.fillet(window.edges().filter_by(bd.Axis.X), 2.5)
    return one(plate)


def wbearing():
    x0, x1 = -P.POD_X0 - P.BEAR_T, -P.POD_X0
    return one(rod_x(P.BEAR_R, x0, x1, P.AXIS_Y, P.AXIS_Z) - rod_x(P.MSHAFT_R, x0 - 1, x1 + 1, P.AXIS_Y, P.AXIS_Z))


# ------------------------------------------------------------------------------------------------ rotor (disc frame)
def disc_xy(world_deg, r):
    """Disc-frame (x, y) of a point at `world_deg` from +Y towards +Z."""
    a = math.radians(world_deg)
    return -r * math.sin(a), r * math.cos(a)


def weapon():
    """Laser cut disc: two spiral flanks with a tooth step between them, two crescent windows."""
    n, edges = 24, []
    pts = lambda k: [bd.Vector(r * math.cos(a), r * math.sin(a)) for a, r in (  # noqa: E731
        (2 * math.pi / P.TEETH * (k + i / n), P.DISC_R - P.TOOTH * i / n) for i in range(n + 1))]
    flanks = [pts(k) for k in range(P.TEETH)]
    for k, f in enumerate(flanks):
        edges += [bd.Spline(*f), bd.Line(f[-1], flanks[(k + 1) % P.TEETH][0])]
    face = bd.make_face(bd.Wire(edges))
    roots = [v for v in face.vertices() if abs(math.hypot(v.X, v.Y) - (P.DISC_R - P.TOOTH)) < 0.05]
    face = bd.fillet(roots, 0.8)
    web = math.degrees(math.atan2(*reversed(disc_xy(135, 1))))   # the web carries the lock pin hole
    for a in (web + 90, web - 90):
        s, m = P.WIN_HALF, math.radians(a)
        arc = lambda r, d0, d1: bd.CenterArc((0, 0), r, d0, d1 - d0)  # noqa: E731
        o, i = arc(P.WIN_R1, a - s, a + s), arc(P.WIN_R0, a - s, a + s)
        win = bd.make_face(bd.Wire([o, bd.Line(o @ 1, i @ 1), i, bd.Line(i @ 0, o @ 0)]))
        face -= bd.fillet(win.vertices(), P.WIN_BLEND)
    disc = bd.Pos(0, 0, -P.DISC_T / 2) * bd.extrude(face, P.DISC_T)
    disc -= rod_z(P.MSHAFT_R + 0.02, -5, 5) + rod_z(P.PIN_R + 0.1, -5, 5, *disc_xy(135, P.PIN_OFF * math.sqrt(2)))
    for a in P.BELL_ANG:
        x, y = disc_xy(a, P.BOLT_R)
        disc -= rod_z(P.M3_CLEAR / 2, -5, 5, x, y)
        disc -= bd.Pos(x, y, -P.DISC_T / 2 + (P.CSK_K + P.CSK_GAP) / 2) * bd.Cone(P.CSK_R + P.CSK_GAP, 1.5 + P.CSK_GAP, P.CSK_K + P.CSK_GAP)
    return one(disc)


def whub():
    """Black printed spacer between the bell and the disc."""
    z0, z1 = P.DISC_T / 2, P.DISC_T / 2 + P.HUB_T
    hub = rod_z(P.WHUB_R, z0, z1) - rod_z(P.MSHAFT_R + 0.02, 0, 20)
    for a in P.BELL_ANG:
        hub -= rod_z(P.M3_CLEAR / 2, 0, 20, *disc_xy(a, P.BOLT_R))
    return one(hub)


# ------------------------------------------------------------------------------------------------ forks
def bracket_r():
    """Fork bracket: flange on the pod's front wall, two lugs outside the tines, a spacer between them."""
    y0, y1 = P.POD_Y, P.POD_Y + P.LUG_L
    part = span(P.BR_X0, P.BR_X1, y0, y0 + P.BR_T, P.BR_Z0, P.BR_Z1)
    part = bd.fillet(part.edges().filter_by(bd.Axis.Y), 1.8)
    a, b = P.TINE_X[0] - P.TINE_T / 2, P.TINE_X[1] + P.TINE_T / 2
    for x0, x1 in ((a - P.LUG_T, a), (b, b + P.LUG_T)):
        lug = span(x0, x1, y0, y1, P.LUG_Z0, P.LUG_Z1)
        part += bd.fillet([e for e in lug.edges().filter_by(bd.Axis.X) if e.center().Y > y0 + 1], 3.0)
    part += span(a + P.TINE_T, b - P.TINE_T, y0, y1 - 0.4, P.PIVOT_Z - 2.6, P.PIVOT_Z + 2.6)
    for y in P.PIVOT_Y:
        part -= rod_x(P.M2_CLEAR / 2, a - 9, b + 9, y, P.PIVOT_Z)
        part -= rod_x(2.1, b + P.LUG_T - P.LUG_CBORE, b + 9, y, P.PIVOT_Z)
        part -= rod_x(1.6, a - P.LUG_T - 1, a - P.LUG_T + 3.1, y, P.PIVOT_Z)          # heat-set insert, bolt tension seats it
    for x in P.BR_SCREW_X:
        part -= rod_y(P.M2_CLEAR / 2, y0 - 1, y0 + 9, x, P.BR_SCREW_Z)
    return one(part)


def tine(x):
    """Laser cut steel tine: deep root between the lugs, slim nose with the photo's step."""
    lerp = lambda t: P.TINE_ROOT_Y1 + t * (P.TIP_Y - P.TINE_ROOT_Y1)  # noqa: E731
    z_hi, z_lo = P.PIVOT_Z + 2.8, P.PIVOT_Z - 3.2
    top = lambda t: z_hi + t * (P.TIP_Z + 1.2 + P.STEP_D - z_hi)  # noqa: E731
    low = lambda t: z_lo + t * (P.TIP_Z - z_lo)  # noqa: E731
    s = P.STEP_AT
    pts = [(P.TINE_ROOT_Y0, z_lo), (P.TINE_ROOT_Y1, z_lo), (lerp(1), low(1)), (lerp(1), top(1) - P.STEP_D),
           (lerp(s + 0.03), top(s + 0.03) - P.STEP_D), (lerp(s), top(s)), (P.TINE_ROOT_Y1, z_hi), (P.TINE_ROOT_Y0, z_hi)]
    part = extrude_yz(pts, x - P.TINE_T / 2, x + P.TINE_T / 2)
    inner = [e for e in part.edges().filter_by(bd.Axis.X) if abs(e.center().Y - lerp(s + 0.03)) < 0.01]
    part = bd.fillet(inner, 0.6)
    for y in P.PIVOT_Y:
        part -= rod_x(1.1, x - 5, x + 5, y, P.PIVOT_Z)
    return one(part)


# ------------------------------------------------------------------------------------------------ wheels, lead
def wheel():
    """22 mm wheel, ribbed tyre, printed hub with a D bore (axle frame, axis = X)."""
    w = P.WHEEL_W / 2
    bore = rod_x(P.SHAFT_R, -w - 1, w + 1) & span(-9, 9, -2, 2, -1.6, 1.0)
    body = rod_x(P.WHEEL_R, -w, w)
    for side in (-1, 1):                                        # lightened: rim, 3 mm web, hub
        x0, x1 = sorted((side * P.WEB_T / 2, side * (w + 1)))
        body -= rod_x(P.RIM_R, x0, x1) - rod_x(P.HUB_R, x0, x1)
    for k in range(30):
        body -= bd.Rot(12 * k, 0, 0) * bd.Pos(0, 0, P.WHEEL_R) * bd.Box(2 * w + 1, 1.1, 1.2)
    return one(body - bore)


def lead_wire():
    """Lead pair with a knot (cable tie) under the lid, so a tug never reaches the solder joints."""
    x, y, z = P.LEAD_BASE
    wire = rod(P.LEAD_R, (x, y, P.LID_Z0 - 2.4), (x, y, z + 1.5)) + rod(P.LEAD_R, (x, y, z + 1.5), P.SLEEVE_A)
    wire += bd.Pos(x, y, z + 1.5) * bd.Sphere(P.LEAD_R)
    return one(wire + rod_z(2.6, P.LID_Z0 - 2.4, P.LID_Z0 - 0.1, x, y))


def lead_sleeve():
    return one(rod(P.SLEEVE_R, P.SLEEVE_A, P.SLEEVE_B) - bd.extrude(bd.Plane(P.SLEEVE_A, z_dir=bd.Vector(*P.SLEEVE_A) - bd.Vector(P.LEAD_X, P.LEAD_Y, P.TOP_Z + 1.5)) * bd.Circle(P.LEAD_R), 3, both=True))


def lead_plug():
    a, b = bd.Vector(*P.SLEEVE_B), bd.Vector(*P.PLUG_B)
    return one(bd.extrude(bd.Plane(a, x_dir=(0, 1, 0), z_dir=b - a) * bd.Rectangle(P.PLUG_H, P.PLUG_W), (b - a).length))


PARTS = {"chassis": chassis, "lid_r": lid_r, "lid_l": lid_l, "upright_r": upright_r, "upright_l": upright_l, "wbearing": wbearing,
         "weapon": weapon, "whub": whub, "wheel": wheel,
         "bracket_r": bracket_r, "bracket_l": lambda: flip(bracket_r()),
         "tine_r0": lambda: tine(P.TINE_X[0]), "tine_r1": lambda: tine(P.TINE_X[1]),
         "tine_l0": lambda: tine(-P.TINE_X[0]), "tine_l1": lambda: tine(-P.TINE_X[1]),
         "lead_wire": lead_wire, "lead_sleeve": lead_sleeve, "lead_plug": lead_plug}
